"""The AI that teaches itself to use a hand, in five stages.

1. Meet the body     pulse each motor line and watch the sense lines and the camera
2. Practice          pick target poses, try to reach them, improve a model of each finger
3. Watch a demo      see a person's hand grab an object and extract the movement
4. Grab it           copy the movement on the real object; adjust grip after every slip or crack
5. Assist            watch a person's arm approach an object and help only when the intent is clear

It learns a model of its own body instead of pure trial and error, so it needs tens of
attempts rather than millions. That matters on a real hand worn by a real person.
It only uses Body calls. It never reads the simulator's hidden settings.
"""
import math
import random

from body import Stop
from geometry import FINGERS, vision_curl

NAMED_POSES = [("open hand", [5, 5, 5, 5, 5]), ("relaxed", None), ("fist", [150, 240, 240, 240, 240]),
               ("point", [140, 8, 240, 240, 240]), ("thumbs up", [8, 240, 240, 240, 240]),
               ("peace sign", [140, 8, 8, 240, 240]), ("pinch", [95, 120, 40, 40, 40])]


def an(kind):
    label = {"handle": "door handle"}.get(kind, kind)
    return ("an " if label[0] in "aeiou" else "a ") + label


def solve3(a, b):
    """Solve a 3x3 linear system by Gaussian elimination."""
    m = [row[:] + [v] for row, v in zip(a, b)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(m[r][c]))
        m[c], m[p] = m[p], m[c]
        if abs(m[c][c]) < 1e-12:
            return None
        for r in range(3):
            if r != c:
                k = m[r][c] / m[c][c]
                m[r] = [x - k * y for x, y in zip(m[r], m[c])]
    return [m[r][3] / m[r][r] for r in range(3)]


def fit_line(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx < 1e-9:
        return 0.0, my, 0.0
    a = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    b = my - a * mx
    ss = sum((y - my) ** 2 for y in ys) or 1e-9
    r2 = 1 - sum((y - (a * x + b)) ** 2 for x, y in zip(xs, ys)) / ss
    return a, b, r2


class BodyMap:
    """What the AI has learned about its own body."""

    def __init__(self):
        self.motor_of = [None] * 5      # finger -> motor line
        self.sign = [1] * 5             # finger -> power sign that curls it
        self.sense_of = [None] * 5      # finger -> sense line
        self.cal = [(0.0, 0.0, 0.0)] * 5  # finger -> (degrees per count, offset, fit quality)
        self.deadband = [0.1] * 5
        self.low = [0.0] * 5
        self.high = [180.0] * 5
        self.model = [None] * 5         # finger -> (a, b, c): rate = a*u - b*q + c

    def ready(self):
        return all(m is not None for m in self.motor_of) and all(s is not None for s in self.sense_of)

    def as_dict(self):
        return {"motor": [None if m is None else f"M{m + 1}" for m in self.motor_of],
                "sense": [None if s is None else f"S{s + 1}" for s in self.sense_of],
                "sign": self.sign, "deadband": [round(d, 3) for d in self.deadband],
                "range": [[round(l), round(h)] for l, h in zip(self.low, self.high)],
                "model": [None if m is None else [round(v, 2) for v in m] for m in self.model],
                "fit": [round(c[2], 4) for c in self.cal]}


class Learner:
    def __init__(self, body, say=None, metric=None, rng=None):
        self.b = body
        self.say = say or print
        self.metric = metric or (lambda kind, data: None)
        self.map = BodyMap()
        self.data = [[] for _ in range(5)]     # (u, q, rate) samples per finger
        self.demo = {}
        self.grip = {}                          # object kind -> target force per finger (N) or effort
        self.rng = rng or random.Random(11)
        self.trials = 0

    # ---------- senses ----------
    def vision(self, frames=1):
        acc = [0.0] * 5
        for k in range(frames):
            if k:
                self.b.wait(1 / 30)
            cam = self.b.look()
            pts = [(x, -y, d) for x, y, d in cam["hand"]]
            for i, v in enumerate(vision_curl(pts)):
                acc[i] += v
        return [a / frames for a in acc]

    def curls(self, reading=None):
        r = reading or self.b.read()
        out = []
        for i in range(5):
            n = self.map.sense_of[i]
            a, c, _ = self.map.cal[i]
            out.append(a * r["S"][n] + c)
        return out

    def forces(self, reading):
        if not reading["F"]:
            return None
        return [reading["F"][self.map.sense_of[i]] for i in range(5)]

    def effective(self, i, power):
        """Power on finger i's line, turned into 'curl effort' after its sign and dead zone."""
        u = power * self.map.sign[i]
        db = self.map.deadband[i]
        return math.copysign(max(0.0, abs(u) - db) / (1 - db), u)

    def power_for(self, i, effort, cap=0.85):
        if abs(effort) < 0.01:
            return 0.0
        db = self.map.deadband[i]
        p = math.copysign(min(1.0, abs(effort)) * (1 - db) + db, effort)
        return max(-cap, min(cap, p * self.map.sign[i]))

    def drive_finger(self, i, effort):
        self.b.drive(self.map.motor_of[i], self.power_for(i, effort))

    # ---------- stage 1 ----------
    def meet(self):
        b = self.b
        self.say("Stage 1 · Meet the body. I have five motor lines and five sense lines, and I don't know what any of them do yet.")
        b.stop()
        b.wait(1.0)
        motor_of, sign, sense_of = [None] * 5, [1] * 5, [None] * 5
        samples = []
        for line in range(5):
            found = None
            for p in (0.4, -0.4):
                base_s, base_v = b.read()["S"], self.vision(6)
                b.drive(line, p)
                b.wait(0.25)
                b.drive(line, 0.0)
                b.wait(0.05)
                s, v = b.read()["S"], self.vision(3)
                ds = [s[n] - base_s[n] for n in range(5)]
                dv = [v[i] - base_v[i] for i in range(5)]
                i = max(range(5), key=lambda k: abs(dv[k]))
                n = max(range(5), key=lambda k: abs(ds[k]))
                b.wait(0.9)
                if abs(dv[i]) > 6:
                    found = (i, n, 1 if (dv[i] > 0) == (p > 0) else -1, ds[n], dv[i], p)
                    break
            if not found:
                self.say(f"M{line + 1}: nothing moved. The motor may be unplugged or below its dead zone.")
                continue
            i, n, sgn, d_s, d_v, p = found
            motor_of[i], sign[i] = line, sgn
            if sense_of[i] is None:
                sense_of[i] = n
            way = "curls" if sgn > 0 else "straightens"
            self.say(f"M{line + 1} at {p:+.0%}: the camera saw the {FINGERS[i]} move {d_v:+.0f}°, and S{n + 1} changed by {d_s:+d} counts. "
                     f"So M{line + 1} drives the {FINGERS[i]}, and + power {way} it.")
            self.metric("map", {"line": line, "finger": FINGERS[i], "sense": n, "sign": sgn})
        self.map.motor_of, self.map.sign, self.map.sense_of = motor_of, sign, sense_of
        if not self.map.ready():
            raise RuntimeError("Some lines could not be matched to a finger. Check the wiring and try again.")
        if len(set(motor_of)) < 5 or len(set(sense_of)) < 5:
            raise RuntimeError("Two fingers answered to the same line. Check the wiring and try again.")

        self.say("Now I calibrate each position sensor against what the camera sees, so counts become degrees.")
        for i in range(5):
            xs, ys = [], []
            for p, secs in ((0.3, 0.7), (0.0, 0.9), (-0.3, 0.5), (0.0, 0.7)):
                b.drive(motor_of[i], p * sign[i])
                for _ in range(int(secs * 30)):
                    b.wait(1 / 30)
                    xs.append(b.read()["S"][sense_of[i]])
                    ys.append(self.vision(1)[i])
            a, c, r2 = fit_line(xs, ys)
            self.map.cal[i] = (a, c, r2)
            self.say(f"{FINGERS[i].title()}: 1 count on S{sense_of[i] + 1} = {abs(a):.3f}°, camera agreement {r2:.1%}.")
        b.stop()

        self.say("Finding each motor's dead zone: the smallest power that actually moves the finger.")
        for i in range(5):
            b.wait(0.6)
            q0 = self.curls()[i]
            p = 0.0
            while p < 0.3:
                p += 0.02
                b.drive(motor_of[i], p * sign[i])
                b.wait(0.12)
                if abs(self.curls()[i] - q0) > 1.5:
                    break
            self.map.deadband[i] = max(0.0, p - 0.02)
            b.drive(motor_of[i], 0.0)
        self.say("Dead zones: " + ", ".join(f"{FINGERS[i]} {self.map.deadband[i]:.2f}" for i in range(5)) + ".")

        self.say("Gently finding how far each finger can curl and straighten.")
        for i in range(5):
            for effort, attr in ((0.55, "high"), (-0.55, "low")):
                self.drive_finger(i, effort)
                last, still, t0 = self.curls()[i], 0, b.time
                while b.time - t0 < 2.0:
                    b.wait(0.05)
                    r = b.read()
                    q = self.curls(r)[i]
                    still = still + 1 if abs(q - last) < 0.25 else 0
                    last = q
                    if still >= 4:
                        break
                getattr(self.map, attr)[i] = last
            b.drive(motor_of[i], 0.0)
        b.wait(0.8)
        self.say("Range of motion: " + ", ".join(f"{FINGERS[i]} {self.map.low[i]:.0f}–{self.map.high[i]:.0f}°" for i in range(5)) + ".")
        self.babble(1.6)
        self.refit()
        self.metric("bodymap", self.map.as_dict())
        self.say("I know my body now: which line moves which finger, which way, how far, and roughly how fast.")

    def babble(self, seconds):
        """Random small movements, like a baby's motor babbling, to collect data for the model."""
        efforts = [0.0] * 5
        t0 = self.b.time
        while self.b.time - t0 < seconds:
            for i in range(5):
                if self.rng.random() < 0.15:
                    efforts[i] = self.rng.uniform(-0.4, 0.7)
                self.drive_finger(i, efforts[i])
            self.sample_step([self.effective(i, self.power_for(i, efforts[i])) for i in range(5)])
        self.b.stop()

    def sample_step(self, efforts, dt=1 / 30):
        before = self.curls()
        self.b.wait(dt)
        after = self.curls()
        for i in range(5):
            near_end = after[i] > self.map.high[i] - 4 or after[i] < self.map.low[i] + 4
            if not near_end:
                self.data[i].append((efforts[i], (before[i] + after[i]) / 2, (after[i] - before[i]) / dt))
                if len(self.data[i]) > 3000:
                    del self.data[i][:500]
        return after

    def refit(self):
        for i in range(5):
            d = self.data[i]
            if len(d) < 20:
                continue
            ata = [[0.0] * 3 for _ in range(3)]
            atb = [0.0] * 3
            for u, q, r in d:
                row = (u, -q, 1.0)
                for x in range(3):
                    atb[x] += row[x] * r
                    for y in range(3):
                        ata[x][y] += row[x] * row[y]
            for x in range(3):
                ata[x][x] += 1e-3
            s = solve3(ata, atb)
            if s and s[0] > 10:
                self.map.model[i] = (s[0], max(0.05, s[1]), s[2])

    # ---------- stage 2 ----------
    def hold_effort(self, i, q, target, gain=4.0):
        m = self.map.model[i] or (300.0, 1.5, 90.0)
        a, bq, c = m
        return (gain * (target - q) + bq * q - c) / a

    def reach(self, target, seconds=1.0, record=True):
        b = self.b
        err = []
        t0 = b.time
        q = self.curls()
        while b.time - t0 < seconds:
            eff = [max(-1.0, min(1.0, self.hold_effort(i, q[i], target[i]))) for i in range(5)]
            for i in range(5):
                self.drive_finger(i, eff[i])
            ue = [self.effective(i, self.power_for(i, eff[i])) for i in range(5)]
            q = self.sample_step(ue) if record else (b.wait(1 / 30) or self.curls())
            if b.time - t0 > seconds - 0.25:
                err.append(sum(abs(q[i] - target[i]) for i in range(5)) / 5)
        return sum(err) / max(1, len(err))

    def practice(self, trials=24):
        self.say(f"Stage 2 · Practice. I'll pick {trials} poses, try to reach each one in a second, and learn from every miss.")
        for n in range(trials):
            if n < len(NAMED_POSES):
                name, pose = NAMED_POSES[n]
                pose = pose or [self.map.low[i] + 0.3 * (self.map.high[i] - self.map.low[i]) for i in range(5)]
            else:
                name = "random pose"
                pose = [self.rng.uniform(self.map.low[i] + 8, self.map.high[i] - 8) for i in range(5)]
            target = [max(self.map.low[i] + 3, min(self.map.high[i] - 3, pose[i])) for i in range(5)]
            err = self.reach(target)
            self.trials += 1
            self.refit()
            self.metric("practice", {"trial": self.trials, "pose": name, "error": round(err, 2)})
            if n < 3 or n % 4 == 3 or n == trials - 1:
                self.say(f"Try {n + 1} · {name}: off by {err:.1f}° on average.")
        self.b.stop()
        self.b.wait(0.5)

    # ---------- stage 3 ----------
    def watch(self, kind):
        self.say(f"Stage 3 · Watch a demonstration. A person grabs {an(kind)} on video; I track their 21 hand points.")
        b = self.b
        samples = []
        duration = 3.2
        b.stop()
        t0 = b.time
        b.start_demo(kind, duration)
        while b.time - t0 < duration:
            b.wait(1 / 30)
            look = b.look()
            if look.get("source") == "video":
                pts = [(x, -y, d) for x, y, d in look["hand"]]
                samples.append((b.time - t0, vision_curl(pts)))
        if len(samples) < 20:
            raise RuntimeError("I could not see the demonstration.")
        opened = [min(s[1][i] for s in samples) for i in range(5)]
        tail = [s for s in samples if s[0] > duration - 0.5]
        closed = [sorted(s[1][i] for s in tail)[len(tail) // 2] for i in range(5)]
        onset = []
        for i in range(5):
            t_on = next((t for t, v in samples if t > 0.6 and v[i] > opened[i] + 8), duration)
            onset.append(t_on)
        start = min(onset)
        t90 = max(next((t for t, v in samples if t > start and v[i] >= opened[i] + 0.9 * (closed[i] - opened[i])), duration) for i in range(5))
        self.demo[kind] = {"open": opened, "closed": closed, "close_time": max(0.3, t90 - start), "order": sorted(range(5), key=lambda i: onset[i])}
        lead = FINGERS[self.demo[kind]["order"][0]]
        self.say(f"The person opened wide, then closed in {t90 - start:.1f} s, starting with the {lead}. "
                 f"Final pose: " + ", ".join(f"{FINGERS[i]} {closed[i]:.0f}°" for i in range(5)) + ".")
        self.metric("demo", {"kind": kind, "open": [round(v) for v in opened], "closed": [round(v) for v in closed]})

    # ---------- stage 4 ----------
    def grab(self, kind, max_tries=12):
        b = self.b
        if kind not in self.demo:
            self.watch(kind)
        demo = self.demo[kind]
        sensing = b.has_force
        target = self.grip.get(kind, 0.6 if sensing else 0.25)
        how = "fingertip force sensors" if sensing else "motor stall (no force sensors)"
        self.say(f"Stage 4 · Grab the {kind}. I'll copy the demonstration and feel for contact using {how}.")
        streak, n = 0, 0
        too_soft, too_hard = 0.0, None
        while streak < 3 and n < max_tries:
            n += 1
            open_pose = [max(self.map.low[i] + 2, min(self.map.high[i] - 2, demo["open"][i])) for i in range(5)]
            self.reach(open_pose, 0.7, record=False)
            b.place(kind)
            b.wait(0.3)
            seen = b.look()["objects"]
            if not seen:
                raise RuntimeError("The camera does not see the object.")
            outcome, total = self.close_and_lift(kind, demo, target, sensing)
            self.metric("grab", {"kind": kind, "attempt": n, "outcome": outcome, "target": round(target, 2), "total": round(total, 2)})
            unit = "N per finger" if sensing else "extra effort"
            felt = f"{total:.1f} N at the fingertips" if sensing else "no force sensors"
            if outcome == "held":
                streak += 1
                self.say(f"Attempt {n}: held it ({felt}, aiming {target:.2f} {unit}).")
            elif outcome == "dropped":
                # remember the firmest grip that still slipped; aim between it and the softest that cracked
                streak = 0
                too_soft = max(too_soft, target)
                target = math.sqrt(too_soft * too_hard) if too_hard else target * 1.45
                self.say(f"Attempt {n}: it slipped ({felt}). Next time I'll grip harder: {target:.2f} {unit}.")
            else:
                streak = 0
                too_hard = min(too_hard, target) if too_hard else target
                target = math.sqrt(too_soft * too_hard) if too_soft else target * 0.62
                self.say(f"Attempt {n}: I cracked it. Next time I'll grip softer: {target:.2f} {unit}.")
            self.reach([self.map.low[i] + 5 for i in range(5)], 0.6, record=False)
            b.remove()
            b.wait(0.3)
        self.grip[kind] = target
        self.b.stop()
        if streak >= 3:
            self.say(f"Mastered: three good grabs in a row after {n} attempts.")
        else:
            self.say(f"Not mastered after {n} attempts. More practice or better sensors would help.")
        return streak >= 3

    def close_and_lift(self, kind, demo, target, sensing, lift=True):
        b = self.b
        # Close fast to just short of the demonstrated pose, then creep until each finger feels contact.
        # Fast fingers hitting a fragile object break it before any force control can react.
        start = self.curls()
        goal = [min(self.map.high[i] - 2, demo["closed"][i] + 30) for i in range(5)]
        near = [max(start[i], min(goal[i], demo["closed"][i] - 35)) for i in range(5)]
        fast = max(0.3, 0.6 * demo["close_time"])
        creep = 22.0                                    # degrees per second once near the object
        timeout = fast + max((goal[i] - near[i]) / creep for i in range(5)) + 0.5
        contact = [False] * 5
        integ = [0.0] * 5
        still = [0] * 5
        last = start
        t0 = b.time
        phase_end = None
        lifted = False
        grip_total = 0.0
        while True:
            t = b.time - t0
            r = b.read()
            q = self.curls(r)
            f = self.forces(r)
            for i in range(5):
                if not contact[i]:
                    if t < fast:
                        tgt = start[i] + (near[i] - start[i]) * t / fast
                    else:
                        tgt = min(goal[i], near[i] + creep * (t - fast))
                    eff = self.hold_effort(i, q[i], tgt, gain=4.0)
                    felt = sensing and f[i] > 0.12
                    # without touch sensing: the finger has stopped although it was told to keep curling
                    still[i] = still[i] + 1 if abs(q[i] - last[i]) < 0.2 and tgt - q[i] > 4 else 0
                    if felt or (t > fast and still[i] >= 3):
                        contact[i] = True
                        eff = self.hold_effort(i, q[i], q[i], gain=0.0)
                else:
                    hold = self.hold_effort(i, q[i], q[i], gain=0.0)
                    if sensing:
                        integ[i] = max(-0.3, min(0.35, integ[i] + 0.3 * (target - f[i]) / 30))
                        eff = hold + integ[i]
                    else:
                        eff = hold + target
                self.drive_finger(i, max(-1.0, min(1.0, eff)))
            last = q
            done_closing = all(contact[i] or q[i] >= goal[i] - 3 for i in range(5)) or t > timeout
            if done_closing and phase_end is None:
                phase_end = b.time
            if phase_end is not None and not lifted and b.time - phase_end > 0.5:
                grip_total = sum(f) if f else 0.0
                if lift:
                    b.lift()
                lifted = True
            if lifted and b.time - phase_end > 1.6:
                break
            state = b.object_state()
            if state in ("cracked", "dropped"):
                b.wait(0.2)
                break
            b.wait(1 / 30)
        state = b.judge()          # the lab (or the person running it) says what happened
        if hasattr(b, "set_down"):
            b.set_down()           # put it down before letting go
        outcome = "held" if state in ("lifting", "held", "placed") else state
        return outcome, (grip_total if lifted else 0.0)

    # ---------- stage 5 ----------
    def assist(self, kind):
        b = self.b
        self.say(f"Stage 5 · Assist. A person's arm brings the hand toward {an(kind)}. I only help when the intent is clear.")
        for scene, changes_mind in (("reaches, then changes their mind", True), ("reaches and means it", False)):
            self.say(f"Scene: the person {scene}.")
            b.start_approach(kind, changes_mind)
            relaxed = [self.map.low[i] + 0.3 * (self.map.high[i] - self.map.low[i]) for i in range(5)]
            shaped, grabbed, last_d, t0 = False, False, None, b.time
            conf = 0.0
            while b.time - t0 < 4.2:
                seen = b.look()["objects"]
                d = seen[0]["dist"] if seen else 1.0
                speed = 0.0 if last_d is None else (last_d - d) * 30
                last_d = d
                near = max(0.0, min(1.0, (0.25 - d) / 0.15))
                moving_in = 1.0 if speed > 0.03 or d < 0.03 else 0.35
                conf = 0.8 * conf + 0.2 * near * moving_in * (seen[0]["conf"] if seen else 0)
                self.metric("assist", {"scene": scene, "t": round(b.time - t0, 2), "dist": round(d, 3), "confidence": round(conf, 3)})
                if not shaped and conf > 0.55 and d < 0.12:
                    shaped = True
                    self.say(f"Intent looks clear ({conf:.0%}). Opening to fit the {kind}.")
                if shaped and not grabbed and d < 0.012 and abs(speed) < 0.02:
                    grabbed = True
                    self.say("Contact position reached. Grabbing with the grip I learned.")
                    demo = self.demo.get(kind) or {"open": self.map.low, "closed": [h - 20 for h in self.map.high], "close_time": 0.6}
                    outcome, _ = self.close_and_lift(kind, demo, self.grip.get(kind, 0.8), b.has_force, lift=False)
                    self.say(f"Holding it for the person ({outcome}).")
                    break
                if shaped and conf < 0.2:
                    shaped = False
                    self.say("The arm is moving away. Intent dropped, so I relax instead of guessing.")
                pose = [max(self.map.low[i] + 2, (self.demo.get(kind) or {"open": self.map.low})["open"][i]) for i in range(5)] if shaped else relaxed
                eff = [self.hold_effort(i, self.curls()[i], pose[i]) for i in range(5)]
                for i in range(5):
                    self.drive_finger(i, max(-1, min(1, eff[i])))
                b.wait(1 / 30)
            if not grabbed and changes_mind:
                self.say("Correct: no grab when the person changed their mind.")
            b.end_approach()
            self.reach([self.map.low[i] + 5 for i in range(5)], 0.6, record=False)
            b.remove()
            b.stop()
            b.wait(0.4)
