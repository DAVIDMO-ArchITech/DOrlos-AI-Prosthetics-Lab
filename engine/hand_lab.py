"""Run the AI on a hand.

  python hand_lab.py --headless --out run.json       all five stages on a simulated hand, results to a file
  python hand_lab.py --serve                         talk to the Windows app over stdin/stdout (JSON lines)
  python hand_lab.py --headless --port COM5          the same stages on the real hand (needs pyserial)

Messages out (one JSON object per line): frame, log, map, metric, phase, done, error.
Commands in, learning: run {stages, object}, stop, reset {seed, scramble, force_sensors}, options {speed, object},
connect {port}, answer {text}, truth.
Commands in, calibration (engine/calib.py): drive {line, power}, pulse {line, power, seconds},
push {finger, curl} (simulator: a person bends a finger), profile {profile}, goto {targets}, target {targets},
preset {name}, sequence {name or poses}, memory {poses}.
"""
import argparse
import json
import os
import queue
import sys
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from body import LINES, SafeBody, SimWorld, Stop  # noqa: E402
from learner import Learner  # noqa: E402

STAGES = ["meet", "practice", "watch", "grab", "assist"]


def run_stages(learner, stages, kind, phase=lambda name: None):
    if "meet" in stages:
        phase("meet")
        learner.meet()
    if not learner.map.ready():
        raise RuntimeError("Run stage 1 (Meet the body) first.")
    if "practice" in stages:
        phase("practice")
        learner.practice()
    if "watch" in stages:
        phase("watch")
        learner.watch(kind)
    if "grab" in stages:
        phase("grab")
        learner.grab(kind)
    if "assist" in stages:
        phase("assist")
        learner.assist(kind)


def headless(args):
    metrics, log = [], []

    def say(text):
        log.append(text)
        if not args.quiet:
            print(text, flush=True)

    if args.port:
        from serial_body import SerialBody
        world = SerialBody(args.port)
    else:
        world = SimWorld(seed=args.seed, scramble=not args.plain, force_sensors=not args.no_force)
    body = SafeBody(world, log=say)
    ai = Learner(body, say=say, metric=lambda kind, data: metrics.append(dict(data, type=kind)))
    started = time.time()
    run_stages(ai, args.stages.split(","), args.object)
    result = {"object": args.object, "seed": args.seed, "force_sensors": not args.no_force,
              "learned": ai.map.as_dict(), "metrics": metrics, "log": log, "safety": body.events,
              "sim_seconds": round(world.time, 1), "wall_seconds": round(time.time() - started, 1)}
    if hasattr(world, "truth"):
        result["truth"] = world.truth()
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=1)
    return result


class Server:
    """JSON lines over stdin/stdout for the Windows app."""

    def __init__(self):
        self.inbox = queue.Queue()
        self.out_lock = threading.Lock()
        self.options = {"seed": 7, "scramble": True, "force_sensors": True, "object": "egg", "speed": 1.0}
        self.world = None
        self.body = None
        self.learner = None
        self.mover = None
        self.stop_flag = False
        self.quit = False
        self.running = False
        self.answers = queue.Queue()
        self.last_frame = 0.0

    def send(self, msg):
        with self.out_lock:
            sys.stdout.write(json.dumps(msg, separators=(",", ":")) + "\n")
            sys.stdout.flush()

    def reader(self):
        for line in sys.stdin:
            line = line.strip()
            if line:
                try:
                    msg = json.loads(line)
                except ValueError:
                    self.send({"type": "error", "text": "bad command: " + line[:80]})
                    continue
                if msg.get("cmd") == "answer":
                    self.answers.put(msg.get("text", ""))
                else:
                    self.inbox.put(msg)
        self.inbox.put({"cmd": "quit"})

    def ask(self, text):
        """A lab step a person must do on the real hand. The app shows it and replies with an answer."""
        self.send({"type": "ask", "text": text})
        while True:
            if self.poll():
                raise Stop()
            try:
                return self.answers.get(timeout=0.1)
            except queue.Empty:
                pass

    def attach(self, world):
        self.world = world
        self.body = SafeBody(world, log=lambda t: self.send({"type": "log", "text": t, "kind": "safety"}))
        self.learner = Learner(self.body, say=lambda t: self.send({"type": "log", "text": t}),
                               metric=lambda kind, data: self.send({"type": "metric", "kind": kind, "data": data}))
        self.mover = None

    def reset(self, **opts):
        self.options.update({k: v for k, v in opts.items() if k in self.options})
        o = self.options
        if self.world is not None and hasattr(self.world, "close"):
            self.world.close()
        self.attach(SimWorld(seed=int(o["seed"]), scramble=bool(o["scramble"]), force_sensors=bool(o["force_sensors"]),
                             emit=self.on_frame, poll=self.poll))
        self.send({"type": "reset", "options": self.options, "lines": LINES, "real": False})
        self.on_frame(self.world.frame(), force=True)

    def connect(self, port):
        """port: a COM port name for the real hand, or "emulator" for a software microcontroller that speaks
        the same protocol (handshake included), for testing the whole link without hardware."""
        from serial_body import EmulatedPort, SerialBody
        link = EmulatedPort(seed=int(self.options["seed"]), force_sensors=bool(self.options["force_sensors"])) \
            if port == "emulator" else port
        try:
            world = SerialBody(link, force_sensors=bool(self.options["force_sensors"]), ask=self.ask,
                               emit=self.on_frame, poll=self.poll)
        except Exception as e:
            if port == "emulator":
                link.close()
            self.send({"type": "connect", "ok": False, "port": port, "text": str(e)})
            return
        if port == "emulator":
            world.link = link
            world.close = lambda: (SerialBody.close(world), link.close())
        if self.world is not None and hasattr(self.world, "close"):
            self.world.close()
        self.attach(world)
        self.send({"type": "connect", "ok": True, "port": port, "info": world.info})
        self.send({"type": "reset", "options": self.options, "lines": LINES, "real": port != "emulator",
                   "emulated": port == "emulator", "port": port})

    def on_frame(self, frame, force=False):
        # pace the simulation so it plays in real time (times the speed option)
        speed = float(self.options.get("speed") or 0)
        if speed > 0 and not force and not getattr(self.world, "real_time", False):
            wait = (1 / 30) / speed - (time.time() - self.last_frame)
            if wait > 0:
                time.sleep(wait)
        self.last_frame = time.time()
        if self.mover is not None:
            from calib import positions
            frame["percent"] = positions(frame["lines"], self.mover.profile)
        self.send(frame)

    def poll(self):
        if not self.running:
            return False
        while True:
            try:
                msg = self.inbox.get_nowait()
            except queue.Empty:
                return self.stop_flag
            c = msg.get("cmd")
            if c in ("stop", "quit"):
                self.stop_flag = True
                self.quit = self.quit or c == "quit"
            elif c == "options" and "speed" in msg:
                self.options["speed"] = msg["speed"]
            elif c == "target" and self.mover is not None:
                self.mover.targets = list(msg["targets"])
            else:
                self.send({"type": "error", "text": f"busy: '{c}' ignored while the hand is busy"})

    def busy(self, name, job):
        """Run a job that moves the hand; Stop works while it runs."""
        self.stop_flag = False
        self.running = True
        self.send({"type": "busy", "name": name})
        try:
            result = job()
            self.send({"type": "done", "ok": True, "name": name, "result": result})
        except Stop:
            self.world.stop()
            self.send({"type": "log", "text": "Stopped."})
            self.send({"type": "done", "ok": False, "stopped": True, "name": name})
        except Exception as e:  # report and keep serving
            self.world.stop()
            self.send({"type": "error", "text": str(e)})
            self.send({"type": "done", "ok": False, "name": name})
        finally:
            self.running = False

    def run(self, msg):
        stages = msg.get("stages") or STAGES
        kind = msg.get("object") or self.options["object"]

        def job():
            run_stages(self.learner, stages, kind, phase=lambda p: self.send({"type": "phase", "name": p}))
            m = {"type": "map", "learned": self.learner.map.as_dict()}
            if hasattr(self.world, "truth"):
                m["truth"] = self.world.truth()
            self.send(m)
        self.busy("learn", job)

    def calibrate(self, c, msg):
        from calib import PRESETS, SEQUENCES, Mover, memory_test
        if "profile" in msg:
            self.mover = Mover(self.body, msg["profile"])
        if self.mover is None:
            self.send({"type": "error", "text": "Calibrate the hand first."})
            return
        if c == "goto":
            self.busy("goto", lambda: self.mover.goto(msg["targets"], float(msg.get("seconds", 1.5))))
        elif c == "preset":
            self.busy("goto", lambda: self.mover.goto(PRESETS[msg["name"]], 1.5))
        elif c == "sequence":
            poses = msg.get("poses") or SEQUENCES[msg["name"]]
            self.busy("sequence", lambda: [self.mover.goto(p, float(msg.get("seconds", 0.9))) for p in poses])
        elif c == "memory":
            self.busy("memory", lambda: memory_test(self.mover, msg["poses"]))

    def idle(self):
        """Between commands: keep the hand alive (and the picture moving) and hold any pose."""
        if self.mover is not None and any(t is not None for t in self.mover.targets):
            self.mover.step(1 / 30)
        self.world.wait(1 / 30)

    def serve(self):
        threading.Thread(target=self.reader, daemon=True).start()
        self.reset()
        self.send({"type": "ready", "stages": STAGES})
        while not self.quit:
            try:
                msg = self.inbox.get(timeout=0.005)
            except queue.Empty:
                self.idle()
                continue
            c = msg.get("cmd")
            try:
                if c == "quit":
                    break
                if c == "reset":
                    self.reset(**{k: v for k, v in msg.items() if k != "cmd"})
                elif c == "connect":
                    self.connect(msg["port"])
                elif c == "options":
                    for k in ("speed", "object"):
                        if k in msg:
                            self.options[k] = msg[k]
                elif c == "run":
                    self.run(msg)
                elif c == "drive":
                    self.world.drive(int(msg["line"]), float(msg["power"]))
                elif c == "pulse":
                    line, p = int(msg["line"]), float(msg.get("power", 0.4))
                    before = self.body.read()["S"]
                    self.body.drive(line, p)
                    self.world.wait(float(msg.get("seconds", 0.3)))
                    self.body.drive(line, 0.0)
                    after = self.body.read()["S"]
                    self.send({"type": "pulsed", "line": line, "power": p, "before": before, "after": after})
                elif c == "stop":
                    if self.mover is not None:
                        self.mover.relax()
                    self.world.stop()
                elif c == "push":            # simulated or emulated hand: a person bends a finger by hand
                    hand = self.world.hand if hasattr(self.world, "hand") else getattr(getattr(self.world, "link", None), "hand", None)
                    if hand is None:
                        raise RuntimeError("On the real hand, bend the finger yourself.")
                    i, curl = int(msg["finger"]), msg.get("curl")
                    hand.hold_finger(i, hand.fingers[i].max_curl * 0.95 if curl == "max" else curl)
                elif c in ("goto", "preset", "sequence", "memory", "profile"):
                    self.calibrate(c, msg)
                elif c == "target" and self.mover is not None:
                    self.mover.targets = list(msg["targets"])
                elif c == "truth" and hasattr(self.world, "truth"):
                    self.send({"type": "truth", "truth": self.world.truth()})
            except Stop:
                self.world.stop()
            except Exception as e:
                self.send({"type": "error", "text": f"{c}: {e}"})
        if hasattr(self.world, "close"):
            self.world.close()


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="D.Orlo's AI Prosthetics Lab engine")
    p.add_argument("--serve", action="store_true")
    p.add_argument("--headless", action="store_true")
    p.add_argument("--out")
    p.add_argument("--object", default="egg", choices=["egg", "ball", "handle"])
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--stages", default=",".join(STAGES))
    p.add_argument("--plain", action="store_true", help="wire the hand in order instead of scrambled")
    p.add_argument("--no-force", action="store_true", help="hand without fingertip force sensors")
    p.add_argument("--port", help="serial port of the real hand, e.g. COM5")
    p.add_argument("--quiet", action="store_true")
    a = p.parse_args()
    if a.serve:
        Server().serve()
    else:
        headless(a)


if __name__ == "__main__":
    main()
