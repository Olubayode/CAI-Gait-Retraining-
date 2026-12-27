#!/usr/bin/env python3
"""Synthetic multi-position camera validation.

Renders synthetic walking sample videos from rear, front, rear-oblique,
front-oblique and side phone positions with known ground-truth inversion
(-4..+12 deg), projects synthetic 3D landmarks into each view, adds
landmark noise, and runs the production geometry/quality pipeline to
report angle-recovery MAE/bias/coverage per view.

This is synthetic validation of geometry and view sensitivity only. It
does NOT validate pose models against real anatomy; each view still
needs validation against the laboratory reference with real data, and
the synthetic table is the baseline to improve on as real per-view
data arrives.

    python scripts/make_synthetic_views.py
"""
from __future__ import annotations

import argparse
import csv
import math
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cai_gait.quality import assess_frame
from cai_gait.synthetic import (
    SYNTHETIC_VIEWS,
    SyntheticViewConfig,
    project_point,
    recover_inversion_deg,
    synthetic_3d_frame,
    synthetic_truth_deg,
    synthetic_view_experiment,
    synthetic_view_frame,
)

BLUE = (255, 90, 0)      # BGR: blue label text
PURPLE = (200, 0, 160)   # BGR: purple label text
DARK = (30, 30, 30)


def shoe_box_3d(side: str, phase: float):
    """Shoe sole/upper corner points (3D) for rendering one foot."""
    legs = synthetic_3d_frame(phase)
    pts = legs[side]
    heel, big, small = pts["heel"], pts["big_toe"], pts["small_toe"]
    # Sole quad: heel-medial, heel-lateral, small toe, big toe (approx).
    medial = 1.0 if side == "left" else -1.0
    heel_m = (heel[0] + medial * 0.04, heel[1] - 0.03, heel[2])
    heel_l = (heel[0] - medial * 0.04, heel[1] - 0.03, heel[2])
    sole = [heel_m, heel_l, small, big]
    upper = [(x, y + 0.045, z) for x, y, z in sole]
    return sole, upper, pts


def render_view_video(view: str, out_mp4: Path, cfg: SyntheticViewConfig,
                      seconds: float = 6.0) -> None:
    import cv2
    import numpy as np

    azimuth = SYNTHETIC_VIEWS[view]
    n = int(seconds * cfg.fps)
    raw = out_mp4.with_suffix(".raw.mp4")
    writer = cv2.VideoWriter(str(raw), cv2.VideoWriter_fourcc(*"mp4v"),
                             cfg.fps, (cfg.image_width, cfg.image_height))
    for i in range(n):
        phase = 2 * math.pi * (i / cfg.fps) / 1.05  # ~1.05 s gait cycle
        canvas = np.full((cfg.image_height, cfg.image_width, 3), 245,
                         np.uint8)
        # Treadmill belt (projected quad) + floor line.
        belt = [(-0.45, 0.0, -0.9), (0.45, 0.0, -0.9),
                (0.45, 0.0, 0.9), (-0.45, 0.0, 0.9)]
        belt_px = np.array([[int(project_point(p, azimuth, cfg)[0]),
                             int(project_point(p, azimuth, cfg)[1])]
                            for p in belt], np.int32)
        cv2.fillPoly(canvas, [belt_px], (70, 70, 70))
        frame = synthetic_view_frame(i, phase, view, cfg, noise_px=0.0)
        for side, colour in (("left", (0, 140, 255)), ("right", (0, 170, 0))):
            sole, upper, _ = shoe_box_3d(side, phase)
            def px_of(quad):
                return np.array([[int(project_point(p, azimuth, cfg)[0]),
                                  int(project_point(p, azimuth, cfg)[1])]
                                 for p in quad], np.int32)
            # Shoe side walls first, then sole and upper, so the shoe
            # reads as a solid rather than two floating plates.
            for a, b in ((0, 1), (1, 2), (2, 3), (3, 0)):
                wall = [sole[a], sole[b], upper[b], upper[a]]
                cv2.fillPoly(canvas, [px_of(wall)],
                             tuple(max(0, c - 50) for c in colour))
            for quad, shade in ((sole, colour),
                                (upper, tuple(min(255, c + 60) for c in colour))):
                px = px_of(quad)
                cv2.fillPoly(canvas, [px], shade)
                cv2.polylines(canvas, [px], True, DARK, 2)
            pts = frame.side_points(side)
            def p(name):
                lm = pts[name]
                return (int(lm.x), int(lm.y))
            cv2.line(canvas, p("knee"), p("ankle"), colour, 16)
            cv2.line(canvas, p("ankle"), p("heel"), colour, 8)
            for part in ("knee", "ankle", "heel", "big_toe", "small_toe"):
                cv2.circle(canvas, p(part), 7, DARK, -1)
                cv2.circle(canvas, p(part), 4, (255, 255, 255), -1)
        truth_l = synthetic_truth_deg(phase, "left")
        truth_r = synthetic_truth_deg(phase, "right")
        cv2.rectangle(canvas, (0, 0), (cfg.image_width, 92), (25, 25, 25), -1)
        cv2.putText(canvas, f"SYNTHETIC view: {view}",
                    (28, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.05, BLUE, 3,
                    cv2.LINE_AA)
        cv2.putText(canvas,
                    f"known inversion  L {truth_l:+.1f} deg   "
                    f"R {truth_r:+.1f} deg   (ground truth -4..+12)",
                    (28, 78), cv2.FONT_HERSHEY_SIMPLEX, 0.85, PURPLE, 2,
                    cv2.LINE_AA)
        writer.write(canvas)
    writer.release()
    # Re-encode H.264/yuv420p + faststart so iPhones play it smoothly.
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(raw),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(cfg.fps),
         "-movflags", "+faststart", str(out_mp4)], check=True)
    raw.unlink()
    # GIF version (10 fps) for README/results embedding.
    gif = out_mp4.with_suffix(".gif")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(out_mp4),
         "-vf", "fps=10,scale=640:-1:flags=lanczos", str(gif)], check=True)


def make_graph(rows: list[dict], figures: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "svg.fonttype": "none",
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica", "sans-serif"],
        "font.size": 13,
    })
    views = [r["view"] for r in rows]
    mae = [r["mae_deg"] if r["mae_deg"] == r["mae_deg"] else 0 for r in rows]
    mae_c = [r["mae_azimuth_corrected_deg"]
             if r["mae_azimuth_corrected_deg"] == r["mae_azimuth_corrected_deg"]
             else 0 for r in rows]
    cov = [r["coverage_pct"] for r in rows]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    x = range(len(views))
    axes[0].bar([i - 0.2 for i in x], mae, 0.4, label="Production pipeline")
    axes[0].bar([i + 0.2 for i in x], mae_c, 0.4,
                label="With azimuth correction")
    for i, r in enumerate(rows):
        if r["coverage_pct"] < 5:
            axes[0].annotate("no usable\nstrides", (i, 0.4), ha="center",
                             fontsize=11, fontweight="bold")
    axes[0].set_xticks(list(x), views, rotation=18, ha="right")
    axes[0].set_ylabel("Angle recovery MAE (degrees)", fontweight="bold")
    axes[0].set_title("Synthetic angle recovery by camera position\n"
                      "(known truth -4..+12 deg, at initial contact)",
                      fontweight="bold")
    axes[0].legend(fontsize=11)
    axes[0].grid(axis="y", alpha=0.3)
    axes[1].bar(list(x), cov, 0.55, color="#2ca02c")
    for i, v in enumerate(cov):
        axes[1].annotate(f"{v:.0f}%", (i, v + 2), ha="center",
                         fontweight="bold")
    axes[1].set_xticks(list(x), views, rotation=18, ha="right")
    axes[1].set_ylim(0, 112)
    axes[1].set_ylabel("Usable strides (% of evaluated)", fontweight="bold")
    axes[1].set_title("Quality + shoe-width gate coverage by view",
                      fontweight="bold")
    axes[1].grid(axis="y", alpha=0.3)
    fig.tight_layout()
    figures.mkdir(parents=True, exist_ok=True)
    fig.savefig(figures / "synthetic_views.svg")
    fig.savefig(figures / "synthetic_views.png", dpi=150)
    plt.close(fig)


def synthetic_timeseries(cfg: SyntheticViewConfig, seconds: float = 3.15,
                         seed: int = 7) -> list[dict]:
    """Per-frame motion series per view, like the real-data report.

    Three gait cycles (~1.05 s each) of known-truth inversion, the
    production pipeline's recovered angle, and gross-motion heel/ankle
    image trajectories, for every synthetic camera position.
    """
    import random as _random
    rows: list[dict] = []
    n = int(seconds * cfg.fps)
    for view in SYNTHETIC_VIEWS:
        rng = _random.Random(seed)
        for i in range(n):
            phase = 2 * math.pi * (i / cfg.fps) / 1.05
            frame = synthetic_view_frame(i, phase, view, cfg, rng=rng)
            for side in ("left", "right"):
                pts = frame.side_points(side)
                width = abs(pts["big_toe"].x - pts["small_toe"].x)
                usable = bool(assess_frame(frame, side).usable
                              and width >= cfg.min_shoe_width_px)
                rows.append({
                    "view": view, "frame_index": i,
                    "timestamp_s": round(i / cfg.fps, 4), "side": side,
                    "truth_inversion_deg": round(
                        synthetic_truth_deg(phase, side), 3),
                    "recovered_angle_deg": round(
                        recover_inversion_deg(frame, side,
                                              cfg.image_height), 3),
                    "heel_y_px": round(pts["heel"].y, 2),
                    "ankle_y_px": round(pts["ankle"].y, 2),
                    "shoe_width_px": round(width, 2),
                    "usable": usable,
                })
    return rows


def _style(plt) -> None:
    plt.rcParams.update({
        "svg.fonttype": "none",
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica",
                            "sans-serif"],
        "font.size": 13,
    })


def make_motion_graphs(ts: list[dict], figures: Path) -> None:
    """Angle-vs-truth and gross-motion graphs per synthetic view."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    _style(plt)
    views = list(SYNTHETIC_VIEWS)
    # Angle over time vs ground truth (left side), one panel per view.
    fig, axes = plt.subplots(len(views), 1, figsize=(13, 15),
                             sharex=True)
    for ax, view in zip(axes, views):
        rows = [r for r in ts if r["view"] == view and r["side"] == "left"]
        t = [r["timestamp_s"] for r in rows]
        ax.plot(t, [r["truth_inversion_deg"] for r in rows], "k--", lw=2,
                label="Known ground truth")
        ok = [r for r in rows if r["usable"]]
        bad = [r for r in rows if not r["usable"]]
        if ok:
            ax.plot([r["timestamp_s"] for r in ok],
                    [r["recovered_angle_deg"] for r in ok], lw=1.8,
                    color="#1f77b4", label="Recovered (usable frames)")
        if bad:
            ax.plot([r["timestamp_s"] for r in bad],
                    [r["recovered_angle_deg"] for r in bad], ".",
                    color="#d62728", ms=4,
                    label="Recovered (rejected by quality/shoe-width gate)")
        ax.set_title(f"{view} view — left shoe angle over time",
                     fontweight="bold", loc="left")
        ax.set_ylabel("Inversion angle (°)", fontweight="bold")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=9.5, loc="upper right", framealpha=0.9)
    axes[-1].set_xlabel("Time (s) — three synthetic gait cycles",
                        fontweight="bold")
    fig.suptitle("Synthetic views: recovered angle vs known ground truth\n"
                 "(1.5 px landmark noise; research only)",
                 fontsize=16, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    figures.mkdir(parents=True, exist_ok=True)
    fig.savefig(figures / "synthetic_views_angle_timeseries.svg")
    fig.savefig(figures / "synthetic_views_angle_timeseries.png", dpi=150)
    plt.close(fig)
    # Gross motion: heel/ankle vertical trajectories per view.
    fig, axes = plt.subplots(len(views), 1, figsize=(13, 15),
                             sharex=True)
    for ax, view in zip(axes, views):
        for side, colour in (("left", "#1f77b4"), ("right", "#2ca02c")):
            rows = [r for r in ts if r["view"] == view
                    and r["side"] == side]
            t = [r["timestamp_s"] for r in rows]
            ax.plot(t, [r["heel_y_px"] for r in rows], color=colour,
                    lw=2, label=f"{side} heel")
            ax.plot(t, [r["ankle_y_px"] for r in rows], color=colour,
                    lw=1.4, ls=":", label=f"{side} ankle")
        ax.invert_yaxis()
        ax.set_title(f"{view} view — heel/ankle vertical motion",
                     fontweight="bold", loc="left")
        ax.set_ylabel("Image y (px, up = higher)", fontweight="bold")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=9.5, ncol=2, loc="upper right",
                  framealpha=0.9)
    axes[-1].set_xlabel("Time (s) — step rhythm visible as heel lift cycles",
                        fontweight="bold")
    fig.suptitle("Synthetic views: gross gait motion by camera position",
                 fontsize=16, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(figures / "synthetic_views_gross_motion.svg")
    fig.savefig(figures / "synthetic_views_gross_motion.png", dpi=150)
    plt.close(fig)


def update_results_readme(rows: list[dict], results: Path) -> None:
    path = results / "README.md"
    if not path.exists():
        return
    table = "\n".join(
        f"| {r['view']} | {r['azimuth_from_rear_deg']:.0f}° | "
        f"{r['coverage_pct']:.1f}% | {r['median_shoe_width_px']:.1f} | "
        f"{r['bias_deg'] if r['bias_deg'] == r['bias_deg'] else '—'} | "
        f"{r['mae_deg'] if r['mae_deg'] == r['mae_deg'] else '—'} | "
        f"{r['mae_azimuth_corrected_deg'] if r['mae_azimuth_corrected_deg'] == r['mae_azimuth_corrected_deg'] else '—'} |"
        for r in rows)
    section = f"""<!-- synthetic-views:start -->
## Synthetic multi-position validation (known ground truth)

Synthetic walking videos were rendered from five phone positions with
known inversion (-4..+12° at initial contact); synthetic 3D landmarks
were projected into each view, landmark noise (1.5 px) added, and the
production geometry/quality pipeline run per view. Sample videos/GIFs
per view are in `examples/` (`synthetic_<view>_view.mp4/.gif`).

![Synthetic view validation](figures/synthetic_views.svg)

| Camera view | Azimuth from rear | Coverage | Median shoe width (px) | Bias (°) | MAE (°) | MAE with azimuth correction (°) |
|---|---|---|---|---|---|---|
{table}

Download: [synthetic_views.csv](data/synthetic_views.csv) ·
[synthetic_views_timeseries.csv](data/synthetic_views_timeseries.csv)
(per-frame truth, recovered angle and heel/ankle motion per view)

### Practical takeaway for the lab (from this synthetic testing)

> **Rear and front are the measurement positions; rear-oblique is
> usable with correction; front-oblique needs care; side is for
> timing/dorsiflexion only — never inversion.**

Rear (MAE 2.11°) and front (1.68°) recover the known angle best;
rear-oblique improves from 5.50° to 3.89° with azimuth correction;
front-oblique stays poor even corrected (13.06° → 9.45°); side
reports nothing (0% coverage — the gate rejects every stride).

### Synthetic motion graphs (like the real-data report)

Angle over time vs known ground truth, per view:

![Synthetic angle time series](figures/synthetic_views_angle_timeseries.svg)

Gross gait motion — heel/ankle trajectories, per view:

![Synthetic gross motion](figures/synthetic_views_gross_motion.svg)

**Honest scope:** this is synthetic validation of geometry and view
sensitivity only — it does **not** validate pose models against real
anatomy. Rear and front (frontal-plane) views recover the known angle
best; oblique views carry perspective/foreshortening error that a
simple azimuth correction only partly removes; the side view fails the
shoe-width gate (roll is nearly invisible sagittally), so no inversion
angle is reported from it. Each view still needs validation against
the laboratory reference with real data — this table is the synthetic
baseline to replace/improve view by view as real data arrives.

Regenerate: `python scripts/make_synthetic_views.py`
<!-- synthetic-views:end -->
"""
    text = path.read_text()
    if "<!-- synthetic-views:start -->" in text:
        start = text.index("<!-- synthetic-views:start -->")
        end = text.index("<!-- synthetic-views:end -->") + len(
            "<!-- synthetic-views:end -->")
        text = text[:start] + section.rstrip() + text[end:]
    else:
        text = text.rstrip() + "\n\n" + section
    path.write_text(text)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo", default=".")
    ap.add_argument("--your-files",
                    default=str(Path.home() / "workspace/your_files"
                                / "cai-gait-pose-test/synthetic-views"))
    ap.add_argument("--skip-videos", action="store_true")
    args = ap.parse_args()
    repo = Path(args.repo)
    cfg = SyntheticViewConfig()
    rows = synthetic_view_experiment(cfg=cfg)
    data = repo / "results/data"
    data.mkdir(parents=True, exist_ok=True)
    with open(data / "synthetic_views.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    make_graph(rows, repo / "results/figures")
    ts = synthetic_timeseries(cfg)
    with open(data / "synthetic_views_timeseries.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(ts[0].keys()))
        w.writeheader()
        w.writerows(ts)
    make_motion_graphs(ts, repo / "results/figures")
    update_results_readme(rows, repo / "results")
    if not args.skip_videos:
        for dest in (repo / "examples", Path(args.your_files)):
            dest.mkdir(parents=True, exist_ok=True)
            for view in SYNTHETIC_VIEWS:
                render_view_video(view, dest / f"synthetic_{view}_view.mp4",
                                  cfg)
    for r in rows:
        print(r)
    print("wrote synthetic view validation (CSV, graph, results section"
          + ("" if args.skip_videos else ", videos/GIFs") + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
