"""The interface between the AI and a hand: labeled lines, a simulated world and a safety layer.

The AI only ever uses Body: drive a motor line, read the lines, look through the camera, wait.
The same calls work on the simulated hand (SimWorld) and on the real one (serial_body.SerialBody).
"""
import random

from geometry import FINGERS
from sim import DT, OBJECTS, Camera, SimHand, camera_frame, object_view

LINES = [
    ("M1-M5", "Motor", "-1 to +1",
     "Power to each finger motor. The sign sets the direction. Which finger, and which sign curls it, the AI finds out."),
    ("S1-S5", "Position", "0 to 4095",
     "12-bit position sensor on each tendon spool. Raw counts; the zero, direction and scale are unknown until calibrated."),
    ("F1-F5", "Force", "newtons",
     "Fingertip pressure sensor on each finger, on the same connector as the matching position sensor. Optional."),
    ("I", "Current", "amps", "Total current drawn by all five motors. A jump means something is stalled or squeezed."),
    ("E", "Emergency stop", "pressed or not", "A latching button that cuts motor power in hardware. The AI must stop and wait."),
    ("CAM", "Camera", "21 points + objects",
     "Vision output: 21 hand points in image pixels plus relative depth, and the objects in view with label and distance."),
]


class Stop(Exception):
    """Raised inside a run when the user presses Stop."""


class Body:
    """What every hand offers the AI."""
    has_force = True

    def drive(self, line, power): raise NotImplementedError
    def stop(self): raise NotImplementedError
    def read(self): raise NotImplementedError
    def look(self): raise NotImplementedError
    def wait(self, seconds): raise NotImplementedError
    @property
    def time(self): raise NotImplementedError


class SimWorld(Body):
    """A simulated hand plus the lab around it: objects, a demonstration video and a person's arm."""

    def __init__(self, seed=7, scramble=True, force_sensors=True, emit=None, poll=None):
        self.hand = SimHand(seed, scramble, force_sensors)
        self.has_force = force_sensors
        self.cam = Camera()
        self.noise = random.Random(seed + 2000)
        self.emit = emit or (lambda frame: None)
        self.poll = poll or (lambda: False)
        self.frame_every = int(round(1 / 30 / DT))
        self.steps = 0
        self.demo = None          # (hand, script) while a demonstration video plays
        self.approach = None      # function of time giving the object's distance, during assist scenes
        self.status = {}

    # ----- the AI's side -----
    def drive(self, line, power):
        self.hand.set_power(line, power)

    def stop(self):
        for n in range(5):
            self.hand.set_power(n, 0.0)

    def read(self):
        r = self.hand.read_lines()
        r["t"] = round(self.hand.time, 3)
        return r

    def look(self):
        if self.demo:
            return dict(camera_frame(self.cam, self.demo[0].landmarks(), self.noise, object_view(self.cam, self.demo[0], self.noise)), source="video")
        return dict(camera_frame(self.cam, self.hand.landmarks(), self.noise, object_view(self.cam, self.hand, self.noise)), source="live")

    @property
    def time(self):
        return self.hand.time

    def wait(self, seconds):
        for _ in range(max(1, int(round(seconds / DT)))):
            self.tick()

    # ----- the lab's side -----
    def tick(self):
        h = self.hand
        if self.approach:
            d = self.approach(h.time)
            h.offset = (0.0, 0.0, d)
        h.step()
        h.update_object(DT)
        if self.demo:
            self.demo[1](self.demo[0])
        self.steps += 1
        if self.steps % self.frame_every == 0:
            self.emit(self.frame())
            if self.poll():
                self.stop()
                raise Stop()

    def place(self, kind):
        self.hand.place(kind)

    def remove(self):
        self.hand.remove()

    def lift(self):
        if self.hand.obj and self.hand.obj["state"] == "placed":
            self.hand.obj["state"] = "lifting"

    def object_state(self):
        return self.hand.obj["state"] if self.hand.obj else "none"

    def set_down(self):
        """The person (or the lab) supports the object again before the hand lets go."""
        o = self.hand.obj
        if o and o["state"] in ("lifting", "held"):
            o["state"] = "placed"
            o["bad"] = 0.0

    def judge(self):
        """After a lift test: held, dropped or cracked."""
        return self.object_state()

    def hand_force_total(self):
        h = self.hand
        return sum(h.force[i] for i in range(5) if any(h.touch[i]))

    def start_demo(self, kind, seconds=3.2):
        """Play a video of a person's hand (a little larger, no motors) opening, then closing on the object.

        Returns at once. The camera shows the video until it ends."""
        person = SimHand(seed=99, scramble=False, force_sensors=False, scale=1.08)
        start = self.hand.time

        def script(p):
            t = self.hand.time - start
            if t > seconds:
                self.demo = None
                return
            if p.obj is None and t > 0.9:
                p.place(kind)
            for i in range(5):
                q = p.curl(i)
                if t < 0.8:
                    rate = ((5.0 if i == 0 else 8.0) - q) * 6
                elif t < 2.2:
                    rate = 120.0 + 15 * i
                else:
                    rate = 25.0
                p._move(i, rate * DT)
            p.time += DT

        self.demo = (person, script)

    def start_approach(self, kind, changes_mind):
        """A person's arm carries the hand toward an object. Seen from the hand, the object comes closer."""
        self.hand.place(kind)
        start = self.hand.time

        def distance(t):
            s = t - start
            if changes_mind:
                return 0.25 - 0.14 * min(1.0, s / 1.2) if s < 1.6 else min(0.30, 0.11 + 0.2 * (s - 1.6))
            return max(0.0, 0.25 - 0.25 * min(1.0, s / 2.0))

        self.approach = distance

    def end_approach(self):
        self.approach = None
        self.hand.offset = (0.0, 0.0, 0.0)

    def frame(self):
        h = self.hand
        live = self.look()
        f = {"type": "frame", "t": round(h.time, 3), "power": [round(p, 3) for p in h.power],
             "lines": h.read_lines(), "curl": [round(h.curl(i), 1) for i in range(5)],
             "touch": [any(t) for t in h.touch], "force": [round(v, 2) for v in h.force],
             "hand3d": [[round(c, 4) for c in p] for p in h.landmarks()], "camera": live, "status": self.status}
        if h.obj:
            o = h.obj
            c = o["center"]
            f["object"] = {"kind": o["kind"], "label": o["label"], "shape": o["shape"], "radius": o["radius"],
                           "center": [round(c[k] + h.offset[k], 4) for k in range(3)], "state": o["state"]}
        if self.demo:
            f["demo3d"] = [[round(c, 4) for c in p] for p in self.demo[0].landmarks()]
        return f

    def truth(self):
        """The hidden wiring, for checking what the AI discovered. The AI never reads this."""
        h = self.hand
        return {"motor_finger": [FINGERS[i] for i in h.motor_finger], "motor_sign": h.motor_sign,
                "sense_finger": [FINGERS[i] for i in h.sense_finger], "deadband": [round(d, 3) for d in h.deadband]}


class SafeBody(Body):
    """Sits between the AI and any body. The AI cannot switch it off.

    - caps motor power
    - stops everything if total current stays high (a stalled or jammed finger)
    - stops everything if any fingertip pushes harder than a hard limit
    - holds still while the emergency stop is pressed
    """

    def __init__(self, body, max_power=0.85, max_current=2.0, max_force=6.0, log=None):
        self.body = body
        self.has_force = body.has_force
        self.max_power, self.max_current, self.max_force = max_power, max_current, max_force
        self.log = log or (lambda text: None)
        self.high_since = None
        self.events = []
        self.hold_until = -1.0

    def drive(self, line, power):
        if self.body.time < self.hold_until:
            return     # cooling down after a safety stop: motors stay off
        p = max(-self.max_power, min(self.max_power, power))
        self.body.drive(line, p)

    def stop(self):
        self.body.stop()

    def read(self):
        r = self.body.read()
        reason = None
        if r["E"]:
            reason = "emergency stop is pressed"
        if r["I"] > self.max_current:
            self.high_since = self.high_since if self.high_since is not None else r["t"]
            if r["t"] - self.high_since > 0.3:
                reason = f"motor current {r['I']:.2f} A for over 0.3 s"
        else:
            self.high_since = None
        if r["F"] and max(r["F"]) > self.max_force:
            reason = f"fingertip force {max(r['F']):.1f} N is over the {self.max_force:.0f} N limit"
        if reason:
            self.body.stop()
            self.hold_until = self.body.time + 0.5
            self.events.append((r["t"], reason))
            self.log("Safety stop: " + reason)
        return r

    def look(self):
        return self.body.look()

    def wait(self, seconds):
        self.body.wait(seconds)

    @property
    def time(self):
        return self.body.time

    def __getattr__(self, name):
        # lab actions (place, lift, play_demo...) pass straight through to the world
        return getattr(self.body, name)
