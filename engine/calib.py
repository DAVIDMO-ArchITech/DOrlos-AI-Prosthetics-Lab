"""Hand calibration and manual control: the simple, no-AI way to set up and test a hand.

A calibration profile says, for each finger, which sense line reads it, which motor line moves it,
which power sign curls it, and the sensor counts when the finger is fully open and fully closed.
The Windows app builds it step by step (move each finger with your own hand, tap each motor) and
saves it as JSON. With a profile, every finger has a position from 0 % (open) to 100 % (closed).

    {"fingers": [{"name": "thumb", "sense": 2, "motor": 3, "sign": 1, "open": 1820, "closed": 2410}, ...]}
"""

PRESETS = {
    "Open hand": [0, 0, 0, 0, 0],
    "Relaxed": [20, 25, 25, 25, 25],
    "Fist": [80, 85, 85, 85, 85],
    "Point": [80, 0, 85, 85, 85],
    "Pinch": [60, 55, 10, 10, 10],
    "Thumbs up": [0, 85, 85, 85, 85],
    "Peace sign": [80, 0, 0, 85, 85],
}

SEQUENCES = {
    "Finger roll": [[0, 0, 0, 0, 0], [0, 0, 0, 0, 85], [0, 0, 0, 85, 85], [0, 0, 85, 85, 85], [0, 85, 85, 85, 85],
                    [80, 85, 85, 85, 85], [0, 0, 0, 0, 0]],
    "Open-close x3": [[0, 0, 0, 0, 0], [80, 85, 85, 85, 85]] * 3 + [[0, 0, 0, 0, 0]],
    "Count to five": [[80, 85, 85, 85, 85], [80, 0, 85, 85, 85], [80, 0, 0, 85, 85], [80, 0, 0, 0, 85],
                      [80, 0, 0, 0, 0], [0, 0, 0, 0, 0]],
    "Wave": [[0, 0, 0, 0, 0], [0, 40, 40, 40, 40], [0, 0, 0, 0, 0], [0, 40, 40, 40, 40], [0, 0, 0, 0, 0]],
}


def percent(reading, finger):
    span = finger["closed"] - finger["open"]
    if not span:
        return 0.0
    return 100.0 * (reading["S"][finger["sense"]] - finger["open"]) / span


def positions(reading, profile):
    return [round(percent(reading, f), 1) if f.get("sense") is not None and f.get("closed") is not None else None
            for f in profile["fingers"]]


class Mover:
    """Moves fingers to target percentages with a simple PI loop, and keeps holding them there."""

    def __init__(self, body, profile):
        self.body = body
        self.profile = profile
        self.integ = [0.0] * 5
        self.targets = [None] * 5

    def step(self, dt):
        r = self.body.read()
        for i, f in enumerate(self.profile["fingers"]):
            if self.targets[i] is None or f.get("motor") is None or f.get("closed") is None:
                continue
            e = self.targets[i] - percent(r, f)
            self.integ[i] = max(-0.5, min(0.5, self.integ[i] + 0.15 * e * dt))
            u = 0.02 * e + self.integ[i]
            # small motors do nothing below about 10 % power (their dead zone), so start from there
            p = 0.0 if abs(u) < 0.005 else max(-0.85, min(0.85, u + (0.1 if u > 0 else -0.1)))
            self.body.drive(f["motor"], p * f.get("sign", 1))

    def goto(self, targets, seconds=1.5, dt=1 / 50):
        self.targets = list(targets)
        t0 = self.body.time
        while self.body.time - t0 < seconds:
            self.step(dt)
            self.body.wait(dt)
        now = positions(self.body.read(), self.profile)
        return [None if t is None or n is None else round(n - t, 1) for t, n in zip(self.targets, now)]

    def relax(self):
        self.targets = [None] * 5
        self.integ = [0.0] * 5
        self.body.stop()


def memory_test(mover, poses, seconds=1.5):
    """Go to each saved pose from the opposite extreme and measure how close the hand gets.

    Returns one row per pose: the error of each finger in percent of its range."""
    rows = []
    for pose in poses:
        far = [None if p is None else (85 if p < 50 else 0) for p in pose]
        mover.goto(far, seconds * 0.7)
        rows.append(mover.goto(pose, seconds))
    return rows
