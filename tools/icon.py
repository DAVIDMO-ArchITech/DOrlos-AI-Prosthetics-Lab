"""Draw the app icon: the camera's view of an open hand, 21 tracked points joined into a skeleton,
cyan on the dark camera background with the D.Orlo's teal edge, the same look as the app's live camera panel.

Each size is drawn on its own: big sizes get every joint and a faint grid, small sizes keep only thick bones,
so the icon stays sharp at 16 px.
    python tools/icon.py            (needs Pillow) -> src/app.ico, src/app.png
"""
import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BG, EDGE = (12, 18, 24, 255), (9, 125, 116, 255)
GRID, BONE, JOINT = (34, 46, 56, 255), (25, 194, 209, 255), (240, 248, 250, 255)

# Hand points as the camera sees them (palm toward the camera, thumb on the right), in any units.
WRIST = (130, 190)
THUMB = [(165, 172), (187, 141), (207, 115), (221, 93)]
FINGERS = [  # pinky, ring, middle, index: knuckle first, then out to the tip
    [(103, 106), (93, 75), (90, 56), (87, 37)],
    [(121, 102), (118, 60), (117, 32), (117, 10)],
    [(140, 101), (144, 57), (149, 30), (154, 9)],
    [(161, 108), (174, 72), (182, 50), (190, 31)],
]


def layout(size, spread=1.0):
    """Map the hand points into the icon, centered, filling about 78 % of its height.
    spread > 1 fans the fingers wider, which keeps them apart at tiny sizes."""
    pts = [WRIST] + THUMB + [p for f in FINGERS for p in f]
    x0, x1 = min(p[0] for p in pts), max(p[0] for p in pts)
    y0, y1 = min(p[1] for p in pts), max(p[1] for p in pts)
    k = 0.78 * size / (y1 - y0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def m(p):
        return ((p[0] - cx) * k * spread + size / 2, (p[1] - cy) * k + size / 2)
    return m


def render(size):
    ss = 8
    s = size * ss
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    edge = max(1, round(size / 48)) * ss
    radius = int(s * 0.22)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=radius, fill=EDGE)
    d.rounded_rectangle((edge, edge, s - 1 - edge, s - 1 - edge), radius=radius - edge, fill=BG)
    if size >= 48:                                   # faint camera grid
        step = s / 6
        for i in range(1, 6):
            d.line((i * step, edge, i * step, s - edge), fill=GRID, width=ss)
            d.line((edge, i * step, s - edge, i * step), fill=GRID, width=ss)
    m = layout(s, 1.18 if size <= 32 else 1.0)
    bone = (1.5 if size <= 24 else max(2.0, size * 0.032)) * ss
    chains = [[WRIST] + THUMB] + [f for f in FINGERS]
    chains += [[WRIST, FINGERS[0][0]], [WRIST, FINGERS[3][0]], [f[0] for f in FINGERS]]
    for c in chains:
        q = [m(p) for p in c]
        d.line(q, fill=BONE, width=int(bone), joint="curve")
        for x, y in (q[0], q[-1]):                  # round the ends
            d.ellipse((x - bone / 2, y - bone / 2, x + bone / 2, y + bone / 2), fill=BONE)
    if size >= 32:
        r = max(1.3, size * 0.026) * ss
        joints = [WRIST] + THUMB + [p for f in FINGERS for p in f]
        if size < 64:
            joints = [WRIST, THUMB[-1]] + [f[-1] for f in FINGERS]   # tips only when small
        for p in joints:
            x, y = m(p)
            d.ellipse((x - r, y - r, x + r, y + r), fill=JOINT)
    return im.resize((size, size), Image.LANCZOS)


def main():
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    frames = [render(n) for n in sizes]
    src = os.path.join(ROOT, "src")
    frames[-1].save(os.path.join(src, "app.ico"), sizes=[(n, n) for n in sizes], append_images=frames[:-1])
    render(128).save(os.path.join(src, "app.png"))
    preview = os.environ.get("ICON_PREVIEW")
    if preview:
        sheet = Image.new("RGBA", (sum(sizes) + 10 * len(sizes), 266), (32, 32, 32, 255))
        x = 5
        for n, f in zip(sizes, frames):
            sheet.paste(f, (x, 5), f)
            x += n + 10
        sheet.save(os.path.join(preview, "icon-preview.png"))


if __name__ == "__main__":
    main()
