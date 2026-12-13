"""Make the README figures from real runs of the engine on six simulated hands.

    python tools/figures.py            (needs matplotlib; about a minute)

Writes docs/img/practice.png, docs/img/grabs.png and docs/results.json.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "engine"))

from body import SafeBody, SimWorld  # noqa: E402
from learner import Learner  # noqa: E402

SEEDS = [1, 2, 3, 4, 5, 6]
OBJECTS = [("egg", "egg"), ("ball", "ball"), ("handle", "door handle")]
BLUE, ORANGE = "#257de0", "#f47230"          # categorical slots 1 and 2 (validated)
INK, MUTED, GRID = "#1f2328", "#59636e", "#d8dee4"


def run(seed, kind, force, stages):
    world = SimWorld(seed=seed, force_sensors=force)
    body = SafeBody(world)
    metrics = []
    ai = Learner(body, say=lambda t: None, metric=lambda k, d: metrics.append(dict(d, type=k)))
    ai.meet()
    if "practice" in stages:
        ai.practice()
    else:
        ai.practice(8)
    mastered = ai.grab(kind) if "grab" in stages else None
    return metrics, mastered, world.truth(), ai.map.as_dict(), body.events


def collect():
    out = {"practice": {}, "grab": [], "wiring_found": 0, "hands": len(SEEDS)}
    for s in SEEDS:
        metrics, _, truth, learned, _ = run(s, "egg", True, ["practice"])
        out["practice"][s] = [m["error"] for m in metrics if m["type"] == "practice"]
        motors = [None] * 5
        for line, finger in enumerate(truth["motor_finger"]):
            motors[["thumb", "index", "middle", "ring", "pinky"].index(finger)] = f"M{line + 1}"
        out["wiring_found"] += motors == learned["motor"]
    for kind, label in OBJECTS:
        for force in (True, False):
            for s in SEEDS:
                metrics, mastered, _, _, events = run(s, kind, force, ["grab"])
                outcomes = [m["outcome"] for m in metrics if m["type"] == "grab"]
                out["grab"].append({"object": kind, "force": force, "seed": s, "attempts": len(outcomes), "mastered": mastered,
                                    "cracked": outcomes.count("cracked"), "dropped": outcomes.count("dropped"), "safety_stops": len(events)})
    return out


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=9)
    ax.yaxis.grid(True, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def figures(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    img = os.path.join(ROOT, "docs", "img")
    # practice curve
    runs = list(data["practice"].values())
    n = len(runs[0])
    xs = list(range(1, n + 1))
    mean = [sum(r[i] for r in runs) / len(runs) for i in range(n)]
    lo = [min(r[i] for r in runs) for i in range(n)]
    hi = [max(r[i] for r in runs) for i in range(n)]
    fig, ax = plt.subplots(figsize=(8, 3.6), dpi=150)
    style(ax)
    ax.fill_between(xs, lo, hi, color=BLUE, alpha=0.15, lw=0)
    ax.plot(xs, mean, color=BLUE, lw=2)
    ax.plot(xs, mean, "o", color=BLUE, ms=4, mec="white", mew=1)
    ax.set_xlim(1, n)
    ax.set_ylim(0, max(hi) * 1.1)
    ax.set_xlabel("practice try (the first seven are named poses: open, relaxed, fist, point…)", color=MUTED, fontsize=9)
    ax.set_ylabel("degrees off, average finger", color=MUTED, fontsize=9)
    ax.set_title("Stage 2: after meeting its body, the AI already reaches most poses within about 2°", loc="left", color=INK, fontsize=11, fontweight="bold")
    worst = max(range(n), key=lambda i: mean[i])
    ax.annotate("fist: fingers near their limits,\nsprings pulling hardest", (xs[worst], mean[worst]), xytext=(xs[worst] + 2.2, mean[worst] - 0.4),
                fontsize=8, color=MUTED, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.text(n, mean[-1] + max(hi) * 0.06, f"mean of {len(runs)} hands", color=INK, fontsize=9, ha="right")
    ax.text(1.3, max(hi) * 1.02, "band: best and worst hand", color=MUTED, fontsize=8, va="top")
    fig.tight_layout()
    fig.savefig(os.path.join(img, "practice.png"), facecolor="white")
    plt.close(fig)

    # grabs
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.6), dpi=150, gridspec_kw={"width_ratios": [3, 1.4]})
    for ax in (a1, a2):
        style(ax)
    w = 0.36
    for k, (kind, label) in enumerate(OBJECTS):
        for j, (force, color) in enumerate(((True, BLUE), (False, ORANGE))):
            rows = [g for g in data["grab"] if g["object"] == kind and g["force"] == force]
            v = sum(g["attempts"] for g in rows) / len(rows)
            x = k + (j - 0.5) * (w + 0.03)
            a1.add_patch(FancyBboxPatch((x - w / 2, 0), w, v, boxstyle="round,pad=0,rounding_size=0.06", fc=color, ec="none",
                                        mutation_aspect=4))
            a1.text(x, v + 0.12, f"{v:.1f}", ha="center", va="bottom", fontsize=9, color=INK)
    a1.set_xticks(range(len(OBJECTS)))
    a1.set_xticklabels([label for _, label in OBJECTS], color=INK, fontsize=10)
    a1.set_xlim(-0.6, len(OBJECTS) - 0.4)
    a1.set_ylim(0, 7)
    a1.set_ylabel("attempts until 3 good grabs in a row", color=MUTED, fontsize=9)
    a1.set_title("Stage 4: learning each grip", loc="left", color=INK, fontsize=12, fontweight="bold")
    a1.plot([], [], "s", color=BLUE, label="with fingertip force sensors")
    a1.plot([], [], "s", color=ORANGE, label="without (motor stall only)")
    a1.legend(frameon=False, fontsize=9, loc="upper right", labelcolor=INK)
    for j, (force, color) in enumerate(((True, BLUE), (False, ORANGE))):
        rows = [g for g in data["grab"] if g["object"] == "egg" and g["force"] == force]
        v = sum(g["cracked"] for g in rows) / len(rows)
        if v > 0:
            a2.add_patch(FancyBboxPatch((j - w / 2, 0), w, v, boxstyle="round,pad=0,rounding_size=0.06", fc=color, ec="none", mutation_aspect=2))
        a2.text(j, v + 0.05, f"{v:.1f}", ha="center", va="bottom", fontsize=9, color=INK)
    a2.set_xticks([0, 1])
    a2.set_xticklabels(["with", "without"], color=INK, fontsize=10)
    a2.set_xlim(-0.6, 1.6)
    a2.set_ylim(0, 2)
    a2.set_ylabel("per hand", color=MUTED, fontsize=9)
    a2.set_title("Eggs cracked while learning", loc="left", color=INK, fontsize=12, fontweight="bold")
    fig.text(0.01, 0.01, f"Averages over {len(SEEDS)} simulated hands with different motors, springs and scrambled wiring.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(os.path.join(img, "grabs.png"), facecolor="white")
    plt.close(fig)


def main():
    data = collect()
    with open(os.path.join(ROOT, "docs", "results.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1)
    figures(data)
    g = data["grab"]
    print("wiring found on", data["wiring_found"], "of", data["hands"], "hands")
    print("mastered", sum(1 for r in g if r["mastered"]), "of", len(g), "grab runs; safety stops", sum(r["safety_stops"] for r in g))


if __name__ == "__main__":
    main()
