"""A simulated hand that behaves like the real build.

Five tendon motors curl the fingers against return springs. Each finger has a position
sensor on its tendon spool and a pressure sensor on its fingertip. One sensor measures the
total motor current. A camera reports 21 hand points and the objects it sees.

Every simulated hand is a little different (motor strength, springs, dead zones and even the
wiring), so the AI cannot rely on one exact body. Robotics calls this domain randomization.
"""
import math
import random

from geometry import (FINGERS, add, build_hand, dot, landmarks, mul, norm, segment_line_distance,
                      segment_point_distance, sub)

DT = 0.005                       # physics step, seconds (200 per second)
COUNTS_PER_DEG = 4096 / 360 * 0.5  # 12-bit sensor; the spool turns half a degree per degree of curl
FORCE_PER_RATE = 0.03            # newtons of grip per degree/second of blocked motion

OBJECTS = {
    "ball": dict(label="ball", shape="sphere", radius=0.032, center=(0.006, 0.112, 0.050),
                 need=3.0, crush=99.0, rule="thumb+2", weight="150 g"),
    "egg": dict(label="egg", shape="sphere", radius=0.022, center=(0.024, 0.108, 0.038),
                need=1.2, crush=2.0, rule="thumb+2", weight="60 g, cracks above 2 N"),
    "handle": dict(label="door handle", shape="bar", radius=0.011, center=(0.0, 0.112, 0.026),
                   need=6.0, crush=99.0, rule="fingers3", weight="a lever that needs a firm grip"),
}


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class Camera:
    """Weak-perspective camera looking at the palm from the front, a little from the thumb side."""

    def __init__(self, yaw=28.0, pitch=-18.0, scale=1900.0, center=(0.0, 0.085, 0.02)):
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        # rotate about y (yaw), then about x (pitch)
        self.rows = ((cy, 0.0, sy), (sp * sy, cp, -sp * cy), (-cp * sy, sp, cp * cy))
        self.scale = scale
        self.center = center

    def project(self, p):
        v = sub(p, self.center)
        x, y, z = (dot(r, v) for r in self.rows)
        return (320 + self.scale * x, 240 - self.scale * y, self.scale * z)


class SimHand:
    def __init__(self, seed=7, scramble=True, force_sensors=True, scale=1.0):
        r = random.Random(seed)
        self.noise = random.Random(seed + 1000)
        self.fingers = build_hand(scale)
        self.gain = [r.uniform(240, 280)] + [r.uniform(370, 430) for _ in range(4)]
        self.spring = [r.uniform(1.4, 1.8) for _ in range(5)]
        self.rest = [r.uniform(25, 35)] + [r.uniform(52, 66) for _ in range(4)]
        self.deadband = [r.uniform(0.05, 0.10) for _ in range(5)]
        motor_order, sense_order = list(range(5)), list(range(5))
        if scramble:
            r.shuffle(motor_order)
            r.shuffle(sense_order)
        self.motor_finger = motor_order          # motor line n drives this finger
        self.motor_sign = [r.choice((1, -1)) if scramble else 1 for _ in range(5)]
        self.sense_finger = sense_order          # sense and force line n read this finger
        self.sense_sign = [r.choice((1, -1)) if scramble else 1 for _ in range(5)]
        self.sense_offset = [r.uniform(700, 2600) for _ in range(5)]
        self.force_sensors = force_sensors
        self.joints = [[fr * rest for fr in f.fractions] for f, rest in zip(self.fingers, self.rest)]
        self.blocked = [set() for _ in range(5)]
        self.touch = [[False] * 3 for _ in range(5)]
        self.force = [0.0] * 5
        self.power = [0.0] * 5
        self.current = 0.0
        self.estop = False
        self.time = 0.0
        self.obj = None
        self.offset = (0.0, 0.0, 0.0)   # moves the object, for approach scenes and drops
        self.held = [None] * 5          # curl a person is holding a finger at (calibration by hand)

    # ---------- what the AI can touch: lines ----------
    def set_power(self, line, power):
        self.power[line] = clamp(float(power), -1.0, 1.0)

    def read_lines(self):
        s, f = [], []
        for n in range(5):
            i = self.sense_finger[n]
            q = sum(self.joints[i])
            counts = self.sense_offset[n] + self.sense_sign[n] * q * COUNTS_PER_DEG + self.noise.gauss(0, 0.8)
            s.append(int(clamp(round(counts), 0, 4095)))
            tip = self.force[i] * (1.0 if self.touch[i][2] else 0.25 if any(self.touch[i]) else 0.0)
            f.append(round(max(0.0, tip + self.noise.gauss(0, 0.02)), 3) if self.force_sensors else None)
        return {"S": s, "F": f if self.force_sensors else None,
                "I": round(self.current + self.noise.gauss(0, 0.004), 3), "E": self.estop}

    # ---------- physics ----------
    def curl(self, i):
        return sum(self.joints[i])

    def step(self):
        total = 0.04
        for line in range(5):
            i = self.motor_finger[line]
            if self.held[i] is not None:
                self.set_curl(i, self.held[i])
                continue
            u = 0.0 if self.estop else self.power[line] * self.motor_sign[line]
            db = self.deadband[i]
            ue = math.copysign(max(0.0, abs(u) - db) / (1 - db), u)
            rate = self.gain[i] * ue - self.spring[i] * (self.curl(i) - self.rest[i])
            want = rate * DT
            done = self._move(i, want)
            pushed = max(0.0, want - done) if want > 0 else 0.0
            touching = any(self.touch[i])
            target = pushed / DT * FORCE_PER_RATE if touching else 0.0
            self.force[i] += (target - self.force[i]) * min(1.0, DT / 0.02)
            stall = pushed / want if want > 1e-9 else 0.0
            total += abs(ue) * (0.12 + 0.55 * stall)
        self.current = total
        self.time += DT

    def hold_finger(self, i, curl):
        """A person bends finger i to `curl` degrees and holds it there (None lets go)."""
        self.held[i] = None if curl is None else clamp(float(curl), 0.0, self.fingers[i].max_curl)

    def set_curl(self, i, q):
        f = self.fingers[i]
        self.joints[i] = [min(lim, q * fr) for lim, fr in zip(f.limits, f.fractions)]
        self.blocked[i].clear()

    def _move(self, i, dq):
        f, j = self.fingers[i], self.joints[i]
        before = sum(j)
        if dq <= 0:
            self.blocked[i].clear()
            if before > 1e-9:
                k = max(0.0, (before + dq) / before)
                j[:] = [a * k for a in j]
            self._touching(i)
            return sum(j) - before
        moved = 0.0
        for _ in range(4):
            remaining = dq - moved
            free = [k for k in range(3) if k not in self.blocked[i] and j[k] < f.limits[k] - 1e-6]
            if not free or remaining <= 1e-9:
                break
            w = sum(f.fractions[k] for k in free)
            trial = list(j)
            for k in free:
                trial[k] = min(f.limits[k], j[k] + remaining * f.fractions[k] / w)
            hit = self._hit(i, trial)
            if hit is None:
                moved += sum(trial) - sum(j)
                j[:] = trial
                continue
            lo, hi = 0.0, 1.0
            for _ in range(10):
                mid = (lo + hi) / 2
                if self._hit(i, [j[k] + (trial[k] - j[k]) * mid for k in range(3)]) is None:
                    lo = mid
                else:
                    hi = mid
            t = [j[k] + (trial[k] - j[k]) * lo for k in range(3)]
            moved += sum(t) - sum(j)
            j[:] = t
            for k in range(hit + 1):
                self.blocked[i].add(k)
        self._touching(i)
        return moved

    # ---------- object contact ----------
    def _gap(self, a, b, radius):
        o = self.obj
        c = add(o["center"], self.offset)
        if o["shape"] == "sphere":
            return segment_point_distance(c, a, b) - o["radius"] - radius
        return segment_line_distance(a, b, c, (1.0, 0.0, 0.0)) - o["radius"] - radius

    def _solid(self):
        return self.obj is not None and self.obj.get("state") in ("placed", "lifting", "held")

    def _hit(self, i, joints):
        if not self._solid():
            return None
        f = self.fingers[i]
        pts = f.points(joints)
        for k in range(3):
            if self._gap(pts[k], pts[k + 1], f.radius) < 0:
                return k
        return None

    def _touching(self, i):
        if not self._solid():
            self.touch[i] = [False] * 3
            return
        f = self.fingers[i]
        pts = f.points(self.joints[i])
        self.touch[i] = [self._gap(pts[k], pts[k + 1], f.radius) < 0.0008 for k in range(3)]

    # ---------- scene ----------
    def place(self, kind):
        self.obj = dict(OBJECTS[kind], kind=kind, state="placed", bad=0.0)
        self.offset = (0.0, 0.0, 0.0)
        for i in range(5):    # a person sets the object down where it does not overlap the fingers
            while self._hit(i, self.joints[i]) is not None and self.curl(i) > 0:
                self.joints[i] = [max(0.0, a - 2.0) for a in self.joints[i]]
            self._touching(i)

    def remove(self):
        self.obj = None
        for i in range(5):
            self.blocked[i].clear()
            self.touch[i] = [False] * 3
            self.force[i] = 0.0

    def grip_ok(self):
        o = self.obj
        touching = [any(t) for t in self.touch]
        total = sum(self.force[i] for i in range(5) if touching[i])
        if o["rule"] == "thumb+2":
            ok = touching[0] and sum(touching[1:]) >= 2
        else:
            ok = sum(touching[1:]) >= 3
        return ok and total >= o["need"], total

    def update_object(self, dt):
        o = self.obj
        if o is None:
            return
        if o["state"] in ("placed", "lifting", "held") and max(self.force) > o["crush"]:
            o["state"] = "cracked"
            self._release_all()
        if o["state"] == "lifting":
            ok, _ = self.grip_ok()
            o["bad"] = 0.0 if ok else o["bad"] + dt
            if o["bad"] > 0.15:
                o["state"] = "dropped"
                self._release_all()
        if o["state"] == "dropped":
            x, y, z = self.offset
            self.offset = (x, max(-0.25, y - 0.6 * dt), z)

    def _release_all(self):
        for i in range(5):
            self.blocked[i].clear()
            self.touch[i] = [False] * 3

    # ---------- camera ----------
    def landmarks(self):
        return landmarks(self.fingers, self.joints)


def camera_frame(cam, lm, noise, objects=()):
    pts = []
    for p in lm:
        x, y, d = cam.project(p)
        pts.append((round(x + noise.gauss(0, 1.2), 1), round(y + noise.gauss(0, 1.2), 1), round(d + noise.gauss(0, 3.0), 1)))
    return {"hand": pts, "objects": list(objects)}


def object_view(cam, hand, noise):
    o = hand.obj
    if o is None:
        return []
    c = add(o["center"], hand.offset)
    x, y, _ = cam.project(c)
    grasp = OBJECTS[o["kind"]]["center"]
    dist = norm(sub(c, grasp))
    return [{"label": o["label"], "kind": o["kind"], "x": round(x, 1), "y": round(y, 1),
             "r": round(cam.scale * o["radius"], 1), "dist": round(max(0.0, dist + noise.gauss(0, 0.003)), 3),
             "state": o["state"], "conf": round(clamp(0.93 + noise.gauss(0, 0.02), 0, 1), 2)}]
