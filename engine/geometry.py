"""Small 3D vector helpers and the hand's shape. Standard library only."""
import math

FINGERS = ["thumb", "index", "middle", "ring", "pinky"]


def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def norm(a): return math.sqrt(dot(a, a))


def unit(a):
    n = norm(a)
    return (a[0] / n, a[1] / n, a[2] / n)


def angle(a, b):
    """Angle between two vectors, in degrees."""
    c = dot(a, b) / (norm(a) * norm(b) + 1e-12)
    return math.degrees(math.acos(max(-1.0, min(1.0, c))))


def segment_point_distance(p, a, b):
    ab = sub(b, a)
    t = max(0.0, min(1.0, dot(sub(p, a), ab) / (dot(ab, ab) + 1e-12)))
    return norm(sub(p, add(a, mul(ab, t))))


def segment_line_distance(a, b, origin, direction):
    """Distance from segment a-b to an infinite line (used for a bar or handle)."""
    best = float("inf")
    for i in range(9):
        p = add(a, mul(sub(b, a), i / 8))
        v = sub(p, origin)
        best = min(best, norm(sub(v, mul(direction, dot(v, direction)))))
    return best


class Finger:
    """One digit: three segments driven by one tendon motor.

    The wrist sits at the origin, fingers point along +y and the palm faces +z.
    Curling a joint turns its segment from rest_dir toward flex_dir.
    """

    def __init__(self, name, base, rest_dir, flex_toward, lengths, fractions, limits, radius):
        self.name = name
        self.base = base
        self.rest = unit(rest_dir)
        w = sub(flex_toward, mul(self.rest, dot(flex_toward, self.rest)))
        self.flex = unit(w)
        self.lengths = lengths
        self.fractions = fractions
        self.limits = limits
        self.radius = radius

    @property
    def max_curl(self):
        return sum(self.limits)

    def points(self, joints):
        """Base, then the end of each segment, for joint angles in degrees."""
        pts = [self.base]
        total = 0.0
        for length, theta in zip(self.lengths, joints):
            total += math.radians(theta)
            d = add(mul(self.rest, math.cos(total)), mul(self.flex, math.sin(total)))
            pts.append(add(pts[-1], mul(d, length)))
        return pts


def build_hand(scale=1.0):
    """Five digits sized like an adult hand. scale > 1 makes a larger hand."""
    s = scale
    fingers = [Finger("thumb", (0.030 * s, 0.022 * s, 0.008 * s), (0.55, 0.80, 0.25), (-0.75, 0.15, 0.65),
                      (0.040 * s, 0.031 * s, 0.026 * s), (0.40, 0.30, 0.30), (64, 48, 48), 0.010 * s)]
    layout = [("index", 0.030, 0.090, (0.040, 0.024, 0.020)),
              ("middle", 0.008, 0.094, (0.044, 0.028, 0.021)),
              ("ring", -0.013, 0.090, (0.041, 0.027, 0.020)),
              ("pinky", -0.032, 0.082, (0.032, 0.020, 0.018))]
    for name, x, y, lengths in layout:
        fingers.append(Finger(name, (x * s, y * s, 0.0), (x, y, 0.0), (0, 0, 1),
                              tuple(v * s for v in lengths), (0.35, 0.40, 0.25), (90, 105, 75), 0.0085 * s))
    return fingers


def landmarks(fingers, joints):
    """21 hand landmarks in the MediaPipe Hands order: wrist, then 4 per digit from thumb to pinky."""
    out = [(0.0, 0.0, 0.0)]
    for finger, j in zip(fingers, joints):
        out.extend(finger.points(j))
    return out


def vision_curl(lm):
    """Estimate each digit's total curl in degrees from 21 landmarks, the way a camera system would."""
    curls = []
    for d in range(5):
        i = 1 + 4 * d
        pts = [lm[0]] + list(lm[i:i + 4])
        bones = [sub(pts[k + 1], pts[k]) for k in range(4)]
        curls.append(sum(angle(bones[k], bones[k + 1]) for k in range(3)))
    return curls
