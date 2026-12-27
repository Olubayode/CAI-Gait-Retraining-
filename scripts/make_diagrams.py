#!/usr/bin/env python3
"""Generate architecture flowchart + camera-position diagrams (SVG + PNG).

These are real rendered images embedded in README.md and
docs/ARCHITECTURE.md, so the design shows as pictures on GitHub rather
than raw diagram code:

    python scripts/make_diagrams.py --out docs/figures
"""
from __future__ import annotations

import argparse
from pathlib import Path


def _box(ax, xy, w, h, text, face, edge="#333333", fs=12.5, tc="black"):
    from matplotlib.patches import FancyBboxPatch
    x, y = xy
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
        facecolor=face, edgecolor=edge, lw=1.4))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=tc, linespacing=1.35, fontweight="bold")
    return (x, y, w, h)


def _arrow(ax, p, q, style="-", colour="#333333", label=None):
    ax.annotate("", xy=q, xytext=p,
                arrowprops=dict(arrowstyle="->", color=colour, lw=1.6,
                                linestyle=style,
                                shrinkA=2, shrinkB=2))
    if label:
        ax.text((p[0] + q[0]) / 2 + 0.12, (p[1] + q[1]) / 2, label,
                fontsize=11, color=colour, va="center", fontweight="bold")


def flowchart(plt, out: Path):
    fig, ax = plt.subplots(figsize=(11.8, 7.2))
    ax.set_xlim(0, 11.8)
    ax.set_ylim(0, 7.2)
    ax.axis("off")
    ax.set_title("CAI gait retraining — system architecture\n"
                 "(three capture approaches, one downstream pipeline)",
                 fontsize=16, fontweight="bold", pad=12)
    a = _box(ax, (0.3, 5.2), 3.1, 1.15,
             "A: 1 camera, 2D pose\nRTMPose WholeBody", "#dbeafe")
    b = _box(ax, (3.95, 5.2), 3.1, 1.15,
             "B: 1 camera, monocular 3D\nRTMW3D candidate", "#ede9fe")
    c = _box(ax, (7.6, 5.2), 3.1, 1.15,
             "C: 2 cameras, calibrated\ntriangulation", "#dcfce7")
    u = _box(ax, (3.4, 3.85), 4.2, 0.95,
             "Unified landmark / segment data\n+ quality control", "#fef9c3")
    bio = _box(ax, (3.4, 2.65), 4.2, 0.95,
               "Biomechanical engine\ngait events · joint angles ·\nspatiotemporal metrics",
               "#ffedd5")
    p = _box(ax, (3.4, 1.45), 4.2, 0.95,
             "Personalized assessment\nindividual baseline · MDC band ·\nuncertainty · indeterminate verdicts",
             "#fce7f3")
    r = _box(ax, (3.4, 0.25), 4.2, 0.95,
             "Clinical retraining\nindividualized targets ·\nclinician-supervised feedback",
             "#e0e7ff")
    ref = _box(ax, (8.85, 2.65), 2.7, 0.95,
               "Laboratory reference\nVicon + Bertec +\nMotionMonitor", "#f3f4f6")
    for src in (a, b, c):
        _arrow(ax, (src[0] + src[2] / 2, src[1]),
               (u[0] + u[2] / 2, u[1] + u[3]))
    _arrow(ax, (5.5, u[1]), (5.5, bio[1] + bio[3]))
    _arrow(ax, (5.5, bio[1]), (5.5, p[1] + p[3]))
    _arrow(ax, (5.5, p[1]), (5.5, r[1] + r[3]))
    _arrow(ax, (ref[0], ref[1] + ref[3] / 2),
           (bio[0] + bio[2], bio[1] + bio[3] / 2), style="--",
           colour="#6b7280")
    ax.text(8.22, 3.78, "validation\non same strides", fontsize=10.5, fontweight="bold",
            color="#6b7280", ha="center")
    ax.text(0.3, 4.55, "MediaPipe Pose = baseline adapter\n(same landmark schema)",
            fontsize=11, color="#374151", fontweight="bold")
    fig.tight_layout()
    fig.savefig(out / "architecture_flowchart.svg")
    fig.savefig(out / "architecture_flowchart.png", dpi=150)
    plt.close(fig)


def camera_positions(plt, out: Path):
    """Top-down treadmill with supported phone positions."""
    from matplotlib.patches import FancyBboxPatch, Circle, Polygon
    fig, ax = plt.subplots(figsize=(10.5, 7.5))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 7.5)
    ax.axis("off")
    ax.set_title("Supported phone camera positions (top-down view)\n"
                 "Posterior is primary for lab validation; every view "
                 "needs its own validation",
                 fontsize=15, fontweight="bold", pad=10)
    # Projection screen (front)
    ax.add_patch(FancyBboxPatch((3.6, 6.55), 3.3, 0.42,
                                boxstyle="round,pad=0.02,rounding_size=0.08",
                                facecolor="#111827", edgecolor="#111827"))
    ax.text(5.25, 6.76, "projection screen", color="white", ha="center",
            va="center", fontsize=12, fontweight="bold")
    # Treadmill belt
    ax.add_patch(FancyBboxPatch((4.15, 2.1), 2.2, 4.1,
                                boxstyle="round,pad=0.02,rounding_size=0.15",
                                facecolor="#e5e7eb", edgecolor="#374151",
                                lw=1.6))
    ax.text(5.25, 2.45, "Bertec\ntreadmill", ha="center", fontsize=11, fontweight="bold",
            color="#374151")
    # Participant facing screen (up)
    ax.add_patch(Circle((5.25, 4.85), 0.34, facecolor="#f59e0b",
                        edgecolor="#92400e", lw=1.5, zorder=5))
    ax.annotate("", xy=(5.25, 5.75), xytext=(5.25, 5.25),
                arrowprops=dict(arrowstyle="->", color="#92400e", lw=2.2))
    ax.text(5.72, 5.5, "participant\nfaces screen", fontsize=10.5, fontweight="bold",
            color="#92400e", va="center")
    # feet
    for dx in (-0.22, 0.22):
        ax.add_patch(FancyBboxPatch((5.25 + dx - 0.11, 3.95), 0.22, 0.55,
                                    boxstyle="round,pad=0.01,"
                                             "rounding_size=0.08",
                                    facecolor="#374151",
                                    edgecolor="#374151", zorder=5))

    def phone(x, y, label, sub, colour, target=(5.25, 4.4)):
        ax.add_patch(FancyBboxPatch((x - 0.42, y - 0.26), 0.84, 0.52,
                                    boxstyle="round,pad=0.02,"
                                             "rounding_size=0.1",
                                    facecolor=colour, edgecolor="#111827",
                                    lw=1.3, zorder=6))
        ax.text(x, y, "phone", ha="center", va="center", fontsize=10.5,
                color="white", fontweight="bold", zorder=7)
        # viewing cone
        ax.add_patch(Polygon([(x, y), (target[0] - 0.55, target[1]),
                              (target[0] + 0.55, target[1])],
                             closed=True, facecolor=colour, alpha=0.13,
                             edgecolor="none", zorder=1))
        ax.text(x, y - 0.45, label, ha="center", va="top", fontsize=12,
                fontweight="bold", color="#111827")
        ax.text(x, y - 0.86, sub, ha="center", va="top", fontsize=10.5,
                color="#4b5563")

    phone(5.25, 1.6, "REAR ★ primary (lab)",
          "frontal plane · no face", "#2563eb")
    phone(1.95, 1.6, "REAR-OBLIQUE",
          "pilot · less occlusion", "#7c3aed")
    phone(8.55, 1.6, "REAR-OBLIQUE",
          "other side", "#7c3aed")
    phone(1.55, 4.5, "SIDE (sagittal)",
          "timing + dorsiflexion · weak for\ninversion roll", "#059669")
    phone(8.95, 4.5, "SIDE (other side)",
          "view-specific validation required", "#059669")
    phone(2.15, 6.35, "FRONT-OBLIQUE",
          "frontal plane · face visible", "#d97706",
          target=(5.25, 4.7))
    phone(8.35, 6.35, "FRONT-OBLIQUE",
          "screen may occlude in lab", "#d97706", target=(5.25, 4.7))
    ax.text(5.25, 0.18,
            "Front (straight-on) also supported where screen/privacy allow.\n"
            "No view is assumed equally accurate — each is validated separately.",
            ha="center", va="center", fontsize=10.5, color="#374151")
    fig.tight_layout()
    fig.savefig(out / "camera_positions.svg")
    fig.savefig(out / "camera_positions.png", dpi=150)
    plt.close(fig)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="docs/figures")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    import matplotlib
    matplotlib.use("Agg")
    # svg.fonttype="none" keeps labels as real <text> elements.
    # The default ("path") converts glyphs to <use> references, which
    # GitHub's SVG sanitizer strips -- diagrams then render on GitHub
    # as empty boxes with no text. Generic sans-serif so every
    # viewer (incl. GitHub mobile) has the font.
    matplotlib.rcParams.update({
        "svg.fonttype": "none",
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica",
                            "sans-serif"],
        "font.size": 13,
        "axes.titlesize": 16,
        "axes.titleweight": "bold",
    })
    import matplotlib.pyplot as plt
    flowchart(plt, out)
    camera_positions(plt, out)
    for p in sorted(out.glob("*.*")):
        print(p, p.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
