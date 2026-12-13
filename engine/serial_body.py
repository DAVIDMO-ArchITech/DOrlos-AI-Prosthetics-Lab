"""Drive the real hand over USB serial, using the protocol in docs/INTERFACE.md.

The microcontroller (firmware/hand_controller) reads every sensor and the vision module and sends
one combined stream. This file turns that stream into the same Body calls the simulator offers, so
the AI code does not change between the simulated hand and the real one.

    hand -> PC   D <ms> <S1..S5> <F1..F5> <mA> <estop> <safety>     about 100 times a second
                 H <ms> <x1> <y1> ... <x21> <y21>                    hand points from the vision module
                 O <ms> <id> <x> <y> <w> <h>                         an object box from the vision module
                 ! <code> <text>                                    a safety stop, and why
                 OK <what>                                          reply to a command
                 HELLO DOrlos-Hand <fw> <nonce> <board> force=1 pca=1 ina=1   handshake reply
    PC -> hand   M <line 1-5> <power -1000..1000>                   motor power in thousandths
                 X                                                  stop all motors
                 P                                                  ping (also feeds the watchdog)
                 HELLO <nonce>                                      handshake: prove this is our firmware
                 L <max power> <max mA> <max force counts>          safety limits (force in raw 12-bit counts)
                 C                                                  clear a safety stop (E-stop must be released)
                 R <hz>                                             stream rate

pyserial is only needed for a real port: pip install pyserial
"""
import math
import queue
import random
import threading
import time

from body import Body

VERSION = "1"
NO_SENSOR = -1
SAFETY = {0: "ok", 1: "emergency stop", 2: "motor current", 3: "fingertip force", 4: "watchdog"}


def parse(line):
    """One line from the hand as a dict, or None if it is not understood."""
    p = line.strip().split()
    if not p:
        return None
    try:
        if p[0] == "D" and len(p) == 15:
            v = [int(x) for x in p[1:]]
            return {"type": "D", "ms": v[0], "S": v[1:6], "F": v[6:11], "mA": v[11], "E": bool(v[12]), "safety": v[13]}
        if p[0] == "H" and len(p) == 44:
            v = [int(x) for x in p[2:]]
            return {"type": "H", "ms": int(p[1]), "points": [(v[2 * k], v[2 * k + 1]) for k in range(21)]}
        if p[0] == "O" and len(p) == 7:
            v = [int(x) for x in p[1:]]
            return {"type": "O", "ms": v[0], "id": v[1], "x": v[2], "y": v[3], "w": v[4], "h": v[5]}
        if p[0] == "!":
            return {"type": "!", "code": int(p[1]), "text": " ".join(p[2:])}
        if p[0] == "HELLO" and len(p) >= 5 and p[1] == "DOrlos-Hand":
            info = {"type": "HELLO", "firmware": p[2], "nonce": int(p[3]), "board": p[4]}
            for kv in p[5:]:
                k, _, v = kv.partition("=")
                info[k] = v
            return info
        if p[0] == "OK":
            return {"type": "OK", "text": " ".join(p[1:])}
    except ValueError:
        return None
    return None


def fsr_newtons(adc, full=4095):
    """Rough force from an FSR402 in a divider with a 10 kOhm resistor (FSR to 3.3 V, resistor to ground).

    FSR conductance grows roughly in proportion to force above ~0.2 N. Calibrate with known weights
    (docs/HARDWARE.md); this curve is only a starting point."""
    if adc is None or adc < 0:
        return None
    if adc <= 8:
        return 0.0
    r_fsr = 10000.0 * (full - adc) / adc           # ohms
    micro_siemens = 1e6 / max(r_fsr, 1.0)
    return round(micro_siemens / 80.0, 3)            # about 80 uS per newton for the FSR402


class SerialBody(Body):
    """The real hand. Lab actions (placing objects, lifting, judging) are done by a person."""

    def __init__(self, port, baud=115200, force_sensors=True, ask=None, labels=None, grasp_width=None,
                 grasp_depth=0.12, vision=None, emit=None, poll=None):
        if isinstance(port, str):
            try:
                import serial  # pyserial
            except ImportError:
                raise RuntimeError("Talking to a real hand needs pyserial: run  py -m pip install pyserial") from None
            port = serial.Serial(port, baud, timeout=0.05)
        self.port = port
        self.has_force = force_sensors
        self.ask = ask or (lambda text: input(text + " "))
        self.labels = labels or {1: "object"}
        self.emit = emit or (lambda frame: None)
        self.poll = poll or (lambda: False)
        self.next_frame = 0.0
        self.real_time = True
        self.vision = vision            # optional PC-side camera (vision/webcam_mediapipe.py) instead of the module
        self.grasp_width, self.grasp_depth = grasp_width, grasp_depth
        self.t0 = time.monotonic()
        self.power = [0] * 5
        self.last_sent = 0.0
        self.latest = None
        self.hand_points = [(0, 0)] * 21
        self.objects = []
        self.messages = queue.Queue()
        self.lock = threading.Lock()
        self.demo_until = 0.0
        self.alive = True
        self.info = None
        threading.Thread(target=self._reader, daemon=True).start()
        self.info = self.handshake()
        self._send("L 850 2000 3400")       # power cap, current limit (mA), force limit (about 6 N)
        deadline = time.monotonic() + 3
        while self.latest is None and time.monotonic() < deadline:
            time.sleep(0.01)
        if self.latest is None:
            raise RuntimeError("The hand answered the handshake but sends no sensor data.")

    def handshake(self, tries=3):
        """Prove the other end is our firmware: it must echo a random number back with its details."""
        for _ in range(tries):
            nonce = random.randint(10000, 99999)
            self._send(f"HELLO {nonce}")
            deadline = time.monotonic() + 1.0
            while time.monotonic() < deadline:
                try:
                    msg = self.messages.get(timeout=0.05)
                except queue.Empty:
                    continue
                if msg["type"] == "HELLO" and msg["nonce"] == nonce:
                    return msg
        raise RuntimeError("No handshake: the device on this port is not running the D.Orlo's hand firmware "
                           "(or it is still starting up). Check the port and flash firmware/hand_controller.")

    # ----- link -----
    def _send(self, text):
        self.port.write((text + "\n").encode("ascii"))
        self.last_sent = time.monotonic()

    def _reader(self):
        while self.alive:
            raw = self.port.readline()
            if not raw:
                continue
            msg = parse(raw.decode("ascii", "replace"))
            if not msg:
                continue
            with self.lock:
                if msg["type"] == "D":
                    self.latest = msg
                elif msg["type"] == "H":
                    self.hand_points = msg["points"]
                elif msg["type"] == "O":
                    self.objects = [msg]
                else:
                    self.messages.put(msg)

    def close(self):
        self.stop()
        self.alive = False

    # ----- Body -----
    def drive(self, line, power):
        p = int(round(max(-1.0, min(1.0, power)) * 1000))
        if p != self.power[line] or time.monotonic() - self.last_sent > 0.1:
            self.power[line] = p
            self._send(f"M {line + 1} {p}")

    def stop(self):
        self.power = [0] * 5
        self._send("X")

    def read(self):
        with self.lock:
            d = self.latest
        f = [fsr_newtons(v) for v in d["F"]] if self.has_force else None
        return {"S": list(d["S"]), "F": f, "I": d["mA"] / 1000.0, "E": d["E"], "t": round(self.time, 3)}

    def look(self):
        with self.lock:
            pts = [(float(x), float(y), 0.0) for x, y in self.hand_points]   # 2D module: no depth
            objs = list(self.objects)
        if self.vision is not None and self.vision.hand():
            pts = list(self.vision.hand())
        seen = []
        for o in objs:
            if self.grasp_width and o["w"] > 0:
                depth = self.grasp_depth * self.grasp_width / o["w"]           # pinhole: size shrinks with distance
                dist = max(0.0, depth - self.grasp_depth)
            else:
                dist = 0.0
            seen.append({"label": self.labels.get(o["id"], f"object {o['id']}"), "kind": self.labels.get(o["id"], "object"),
                         "x": o["x"], "y": o["y"], "r": o["w"] / 2, "dist": round(dist, 3), "state": "unknown", "conf": 0.9})
        return {"hand": pts, "objects": seen, "source": "video" if time.monotonic() < self.demo_until else "live"}

    @property
    def time(self):
        return time.monotonic() - self.t0

    def wait(self, seconds):
        end = time.monotonic() + seconds
        while True:
            left = end - time.monotonic()
            if left <= 0:
                return
            if time.monotonic() >= self.next_frame:
                self.next_frame = time.monotonic() + 1 / 30
                self.emit(self.frame())
                if self.poll():
                    self.stop()
                    from body import Stop
                    raise Stop()
            if time.monotonic() - self.last_sent > 0.1:      # keep the watchdog fed while motors run
                if any(self.power):
                    for n, p in enumerate(self.power):
                        self._send(f"M {n + 1} {p}")
                else:
                    self._send("P")
            time.sleep(min(left, 0.01))

    def frame(self):
        r = self.read()
        return {"type": "frame", "t": r["t"], "power": [p / 1000 for p in self.power],
                "lines": {"S": r["S"], "F": r["F"], "I": r["I"], "E": r["E"]}, "camera": self.look(), "real": True,
                "safety": SAFETY.get(self.latest["safety"], "?") if self.latest else "?"}

    # ----- lab actions: a person does these -----
    def place(self, kind):
        self.ask(f"Place the {kind} where the hand can close on it, then press Enter.")

    def remove(self):
        self.ask("Take the object out of the hand, then press Enter.")

    def lift(self):
        self.ask("Gently lift the object by its support so only the hand holds it, then press Enter.")

    def object_state(self):
        return "placed"

    def judge(self):
        a = self.ask("Did the hand hold it (h), drop it (d) or crack it (c)?").strip().lower()[:1]
        return {"h": "held", "d": "dropped", "c": "cracked"}.get(a, "held")

    def start_demo(self, kind, seconds=3.2):
        self.ask(f"Show the camera your own hand: start open, then grab the {kind} within {seconds:.0f} seconds. Press Enter to start.")
        self.demo_until = time.monotonic() + seconds

    def start_approach(self, kind, changes_mind):
        how = "then pull back" if changes_mind else "and stop with the object between the fingers"
        self.ask(f"Bring the hand slowly toward the {kind} {how}. Press Enter to start.")

    def end_approach(self):
        pass


class EmulatedPort:
    """A pretend microcontroller: the simulated hand behind the same text protocol and safety rules as
    the firmware. Use it to test the PC side without hardware."""

    def __init__(self, seed=7, force_sensors=True, rate_hz=100):
        from sim import DT, SimHand, Camera, camera_frame
        self.hand = SimHand(seed, True, force_sensors)
        self.cam, self.camera_frame, self.DT = Camera(), camera_frame, DT
        self.noise = random.Random(seed)
        self.out = queue.Queue()
        self.inbox = queue.Queue()
        self.rate = rate_hz
        self.max_power, self.max_ma, self.max_force_raw = 850, 2000, 3400
        self.safety = 0
        self.high_ms = 0
        self.last_cmd = time.monotonic()
        self.running = True
        threading.Thread(target=self._run, daemon=True).start()

    def write(self, data):
        for line in data.decode("ascii").splitlines():
            self.inbox.put(line.strip())
        return len(data)

    def readline(self):
        try:
            return self.out.get(timeout=0.05)
        except queue.Empty:
            return b""

    def close(self):
        self.running = False

    def _emit(self, text):
        self.out.put((text + "\n").encode("ascii"))

    def _trip(self, code, text):
        if not self.safety:
            self.safety = code
            for n in range(5):
                self.hand.set_power(n, 0.0)
            self._emit(f"! {code} {text}")

    def _command(self, line):
        p = line.split()
        if not p:
            return
        self.last_cmd = time.monotonic()
        if p[0] == "HELLO" and len(p) == 2:
            self._emit(f"HELLO DOrlos-Hand {VERSION} {p[1]} emulator force={int(self.hand.force_sensors)} pca=1 ina=1")
        elif p[0] == "M" and len(p) == 3:
            if self.safety:
                return
            n, v = int(p[1]) - 1, int(p[2])
            v = max(-self.max_power, min(self.max_power, v))
            self.hand.set_power(n, v / 1000.0)
        elif p[0] == "X":
            for n in range(5):
                self.hand.set_power(n, 0.0)
        elif p[0] == "P":
            self._emit("OK hand v" + VERSION)
        elif p[0] == "L" and len(p) == 4:
            self.max_power, self.max_ma, self.max_force_raw = int(p[1]), int(p[2]), int(p[3])
            self._emit("OK L")
        elif p[0] == "C":
            if not self.hand.estop:
                self.safety = 0
                self._emit("OK C")
        elif p[0] == "R" and len(p) == 2:
            self.rate = max(1, min(200, int(p[1])))

    def _run(self):
        t_last = time.monotonic()
        sim_t = 0.0
        next_d, next_h = 0.0, 0.0
        while self.running:
            while not self.inbox.empty():
                self._command(self.inbox.get())
            now = time.monotonic()
            while sim_t < now - t_last:
                self.hand.step()
                sim_t += self.DT
            ms = int(sim_t * 1000)
            if now - self.last_cmd > 0.25 and any(self.hand.power):
                for n in range(5):
                    self.hand.set_power(n, 0.0)
                self._emit("! 4 watchdog: no command for 250 ms")
            r = self.hand.read_lines()
            if r["E"]:
                self._trip(1, "emergency stop pressed")
            if r["I"] * 1000 > self.max_ma:
                self.high_ms += 10
                if self.high_ms > 300:
                    self._trip(2, "motor current over limit")
            else:
                self.high_ms = 0
            if r["F"] and max(self._fsr_adc(v) for v in r["F"]) > self.max_force_raw:
                self._trip(3, "fingertip force over limit")
            if sim_t >= next_d:
                next_d += 1 / self.rate
                f = [self._fsr_adc(v) for v in r["F"]] if r["F"] else [NO_SENSOR] * 5
                self._emit("D %d %s %s %d %d %d" % (ms, " ".join(map(str, r["S"])), " ".join(map(str, f)),
                                                     int(r["I"] * 1000), int(r["E"]), self.safety))
            if sim_t >= next_h:
                next_h += 1 / 30
                pts = self.camera_frame(self.cam, self.hand.landmarks(), self.noise)["hand"]
                self._emit("H %d %s" % (ms, " ".join(f"{int(x)} {int(y)}" for x, y, _ in pts)))
            time.sleep(0.002)

    @staticmethod
    def _fsr_adc(newtons):
        """Inverse of fsr_newtons, so the emulator sends what a real divider would."""
        if newtons <= 0:
            return 0
        r = 1e6 / (newtons * 80.0)
        return int(round(4095 * 10000.0 / (10000.0 + r)))
