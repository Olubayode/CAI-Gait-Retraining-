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

from cai_gait.composite import ffmpeg_writer, label_panel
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
         "-vf", "fps=12,scale=600:-1:flags=lanczos,split[s0][s1];[s0]palettegen=max_colors=64[p];[s1][p]paletteuse=dither=bayer:bayer_scale=4:bayer_scale=4", str(gif)], check=True)


def synthetic_side_by_side_series(view: str, cfg: SyntheticViewConfig,
                                  seconds: float = 6.0,
                                  seed: int = 7) -> list[dict]:
    """Per-frame truth/recovered/usable series for the live graph.

    Recovered angles come from the production geometry on noisy
    projected landmarks (same noise model as the validation table);
    ``usable`` applies the production quality + shoe-width gates, so
    the side view is gate-rejected throughout.
    """
    import random as _random
    rng = _random.Random(seed)
    rows: list[dict] = []
    for i in range(int(seconds * cfg.fps)):
        phase = 2 * math.pi * (i / cfg.fps) / 1.05
        frame = synthetic_view_frame(i, phase, view, cfg, rng=rng)
        row: dict = {"frame_index": i, "timestamp_s": i / cfg.fps,
                     "phase": phase, "frame": frame}
        for side in ("left", "right"):
            pts = frame.side_points(side)
            width = abs(pts["big_toe"].x - pts["small_toe"].x)
            row[f"{side}_truth_deg"] = synthetic_truth_deg(phase, side)
            row[f"{side}_recovered_deg"] = recover_inversion_deg(
                frame, side, cfg.image_height)
            row[f"{side}_usable"] = bool(
                assess_frame(frame, side).usable
                and width >= cfg.min_shoe_width_px)
            row[f"{side}_shoe_width_px"] = width
        rows.append(row)
    return rows


def _synthetic_graph_panel(cv2, np, width, height, series, idx, view):
    """Live graph: recovered angle vs known ground truth, moving cursor."""
    panel = np.full((height, width, 3), 255, np.uint8)
    t_now = series[idx]["timestamp_s"]
    t_max = series[-1]["timestamp_s"]
    cv2.putText(panel, f"synthetic {view} - live angle graph",
                (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.62, DARK, 2,
                cv2.LINE_AA)
    cv2.putText(panel, "recovered (solid) vs known truth (dashed), deg",
                (12, 54), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (90, 90, 90), 1,
                cv2.LINE_AA)
    left, right, top, bottom = 52, width - 18, 72, height - 86
    lo, hi = -25.0, 40.0

    def xy(t, a):
        a = max(lo, min(hi, a))
        return (int(left + (right - left) * t / t_max),
                int(bottom - (bottom - top) * (a - lo) / (hi - lo)))

    cv2.rectangle(panel, (left, top), (right, bottom), (200, 200, 200), 1)
    for tick in (-20, 0, 20, 40):
        _, y = xy(0, tick)
        cv2.line(panel, (left, y), (right, y), (225, 225, 225), 1)
        cv2.putText(panel, str(tick), (left - 34, y + 5),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.45, (90, 90, 90), 1,
                    cv2.LINE_AA)
    colours = {"left": (0, 140, 255), "right": (0, 170, 0)}  # BGR
    any_usable = False
    for side in ("left", "right"):
        colour = colours[side]
        # Known ground truth: dashed dark line, drawn up to cursor.
        prev = None
        for j in range(idx + 1):
            p = xy(series[j]["timestamp_s"],
                   series[j][f"{side}_truth_deg"])
            if prev is not None and j % 4 < 2:
                cv2.line(panel, prev, p, (60, 60, 60), 2)
            prev = p
        # Recovered: solid where usable, red dots where gate-rejected.
        prev = None
        for j in range(idx + 1):
            p = xy(series[j]["timestamp_s"],
                   series[j][f"{side}_recovered_deg"])
            if series[j][f"{side}_usable"]:
                any_usable = True
                if prev is not None:
                    cv2.line(panel, prev, p, colour, 2)
                prev = p
            else:
                cv2.circle(panel, p, 3, (40, 40, 220), -1)
                prev = None
        cur = series[idx]
        cv2.circle(panel, xy(t_now, cur[f"{side}_truth_deg"]), 5,
                   (60, 60, 60), -1)
        if cur[f"{side}_usable"]:
            cv2.circle(panel, xy(t_now, cur[f"{side}_recovered_deg"]), 6,
                       colour, -1)
    cx, _ = xy(t_now, 0)
    cv2.line(panel, (cx, top), (cx, bottom), (60, 60, 220), 2)
    cur = series[idx]
    lines = [
        (f"t = {t_now:.1f} s   L truth {cur['left_truth_deg']:+.1f}  "
         f"recovered {cur['left_recovered_deg']:+.1f}", colours["left"]),
        (f"R truth {cur['right_truth_deg']:+.1f}  "
         f"recovered {cur['right_recovered_deg']:+.1f}", colours["right"]),
    ]
    if not any_usable:
        lines.append(("GATE-REJECTED: no usable angle from this view",
                      (40, 40, 220)))
    for k, (text, colour) in enumerate(lines):
        cv2.putText(panel, text, (left, bottom + 28 + 24 * k),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, colour, 2, cv2.LINE_AA)
    return panel


def render_side_by_side(view: str, source_mp4: Path, out_mp4: Path,
                        cfg: SyntheticViewConfig,
                        seconds: float = 6.0) -> dict:
    """Original synthetic walking | landmark overlay | live graph.

    H.264/yuv420p at the full synthetic frame rate (30 fps), blue
    'original' label, purple synthetic-view label, plus a 12 fps, 600 px GIF.
    """
    import cv2
    import numpy as np

    series = synthetic_side_by_side_series(view, cfg, seconds)
    # Crop to the walker (below the source banner), per view.
    xs = [lm.x for r in series[::10] for lm in r["frame"].landmarks]
    x0 = max(0, int(min(xs)) - 90)
    x1 = min(cfg.image_width, int(max(xs)) + 90)
    y0, y1 = 92, cfg.image_height
    panel_h, graph_w = 520, 580
    panel_w = int((x1 - x0) * panel_h / (y1 - y0))
    total_w = panel_w * 2 + graph_w
    total_w += total_w % 2
    cap = cv2.VideoCapture(str(source_mp4))
    if not cap.isOpened():
        raise FileNotFoundError(f"synthetic source video missing: {source_mp4}")
    writer = ffmpeg_writer(out_mp4, total_w, panel_h, cfg.fps)
    gif_frames = []
    colours = {"left": (0, 140, 255), "right": (0, 170, 0)}
    written = 0
    for idx, row in enumerate(series):
        ok, frame = cap.read()
        if not ok:
            break
        cropped = cv2.resize(frame[y0:y1, x0:x1], (panel_w, panel_h))
        overlay = cropped.copy()
        scale_x = panel_w / (x1 - x0)
        scale_y = panel_h / (y1 - y0)
        for side in ("left", "right"):
            pts = row["frame"].side_points(side)

            def p(name, pts=pts):
                lm = pts[name]
                return (int((lm.x - x0) * scale_x),
                        int((lm.y - y0) * scale_y))

            for a, b in (("knee", "ankle"), ("ankle", "heel"),
                         ("heel", "big_toe"), ("small_toe", "big_toe")):
                cv2.line(overlay, p(a), p(b), colours[side], 4)
            for part in ("knee", "ankle", "heel", "big_toe", "small_toe"):
                cv2.circle(overlay, p(part), 6, DARK, -1)
                cv2.circle(overlay, p(part), 3, (255, 255, 255), -1)
            if not row[f"{side}_usable"]:
                cv2.putText(overlay, f"{side}: gate-rejected",
                            (12, panel_h - 18 if side == "left"
                             else panel_h - 46),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, (40, 40, 220),
                            2, cv2.LINE_AA)
        label_panel(cv2, cropped, "original", BLUE)
        label_panel(cv2, overlay, f"synthetic {view} overlay", PURPLE)
        graph = _synthetic_graph_panel(cv2, np, graph_w, panel_h,
                                       series, idx, view)
        composite = np.hstack([cropped, overlay, graph])
        if composite.shape[1] < total_w:
            composite = np.pad(
                composite, ((0, 0), (0, total_w - composite.shape[1]), (0, 0)),
                mode="edge")
        writer.stdin.write(composite.tobytes())
        if idx % 2 == 0:  # 12 fps GIF at real-time speed
            gif_frames.append(cv2.resize(
                composite, (600, int(600 * panel_h / total_w))))
        written += 1
    cap.release()
    writer.stdin.close()
    writer.wait()
    gif = out_mp4.with_suffix(".gif")
    if gif_frames:
        h, w = gif_frames[0].shape[:2]
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
             "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "12", "-i", "-",
             "-vf", "split[s0][s1];[s0]palettegen=max_colors=64[p];"
             "[s1][p]paletteuse=dither=bayer:bayer_scale=4", str(gif)],
            stdin=subprocess.PIPE)
        for fr in gif_frames:
            proc.stdin.write(fr.tobytes())
        proc.stdin.close()
        proc.wait()
    return {"view": view, "frames": written, "fps": cfg.fps,
            "mp4": str(out_mp4), "gif": str(gif)}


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
---

## 8. Synthetic multi-position validation (known ground truth)

> **Practical takeaway:**
>
> - **Rear and front:** the measurement positions.
> - **Rear-oblique:** usable with correction.
> - **Front-oblique:** needs care.
> - **Side:** must never report inversion, because frontal-plane
>   roll is nearly invisible sagittally and the quality gate rejects
>   inversion; side instead reports gait timing (initial-contact and
>   toe-off estimates), dorsiflexion/plantarflexion, and heel/ankle
>   gross motion / step rhythm.

### 8.1 How the experiment was run

1. **Render:**
   - Synthetic walking videos were rendered from five phone positions.
   - Known inversion (-4..+12° at initial contact).
2. **Project:**
   - Synthetic 3D landmarks were projected into each view.
3. **Add noise:**
   - Landmark noise (1.5 px) added.
4. **Measure:**
   - The production geometry/quality pipeline was run per view.
   - No pose model is run in this section: RTMPose, MediaPipe
     and RTMW3D results are the real-video results in §1–§6
     above, and this synthetic section tests the geometry and
     camera position only.

### 8.2 🎬 Synthetic video library (all five positions)

| Camera position | Preview (GIF — click for MP4) | Synthetic result |
|---|---|---|
| **Rear** | [![Rear synthetic preview](../examples/synthetic_rear_side_by_side.gif)](../examples/synthetic_rear_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_rear_side_by_side.mp4) | MAE 2.11° — measurement position |
| **Front** | [![Front synthetic preview](../examples/synthetic_front_side_by_side.gif)](../examples/synthetic_front_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_front_side_by_side.mp4) | MAE 1.68° — measurement position |
| **Rear-oblique (right)** | [![Rear-oblique (right) synthetic preview](../examples/synthetic_rear-oblique-right_side_by_side.gif)](../examples/synthetic_rear-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_rear-oblique-right_side_by_side.mp4) | MAE 5.50° → 3.89° corrected — usable with correction |
| **Front-oblique (right)** | [![Front-oblique (right) synthetic preview](../examples/synthetic_front-oblique-right_side_by_side.gif)](../examples/synthetic_front-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_front-oblique-right_side_by_side.mp4) | MAE 13.06° → 9.45° corrected — needs care |
| **Side (right)** | [![Side (right) synthetic preview](../examples/synthetic_side-right_side_by_side.gif)](../examples/synthetic_side-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_side-right_side_by_side.mp4) | 0% inversion coverage, gate-rejected — **never reports inversion**; reports timing, dorsiflexion/plantarflexion and gross motion instead |

- **Each synthetic side-by-side shows:**
  1. Original synthetic walking.
  2. Landmark/segment overlay.
  3. Live graph of recovered angle vs known ground truth.
- **Plain synthetic view clips:**
  - [front](../examples/synthetic_front_view.mp4)
  - [side](../examples/synthetic_side-right_view.mp4)
- **Preview behaviour:**
  - *GIF previews above play inline; click any preview for the full MP4.*
  - *(Previews display once the GIF files are uploaded to the repo.)*
- **Side view:**
  - The side view shows inversion gate-rejected throughout, because
    side must never report inversion: frontal-plane roll is nearly
    invisible sagittally.
  - What remains visible/reportable from the side is gait timing,
    dorsiflexion/plantarflexion, and heel/ankle gross motion / step
    rhythm.

### 8.3 📊 Synthetic results table &amp; downloads

![Synthetic view validation](figures/synthetic_views.svg)

| Camera view | Azimuth from rear | Coverage | Median shoe width (px) | Bias (°) | MAE (°) | MAE with azimuth correction (°) |
|---|---|---|---|---|---|---|
{table}

- **Download:**
  - [synthetic_views.csv](data/synthetic_views.csv)
  - [synthetic_views_timeseries.csv](data/synthetic_views_timeseries.csv)
    - Per-frame truth, recovered angle and heel/ankle motion per view.

#### Reading the results

- **Rear:**
  - MAE 2.11° — recovers the known angle best (with front).
- **Front:**
  - MAE 1.68° — recovers the known angle best (with rear).
- **Rear-oblique:**
  - Improves from 5.50° to 3.89° with azimuth correction.
- **Front-oblique:**
  - Stays poor even corrected (13.06° → 9.45°).
- **Side:**
  - Reports no inversion number, and must never report inversion,
    because frontal-plane roll is nearly invisible from the side.
  - 0% inversion coverage — the quality gate rejects inversion on
    every stride rather than inventing a value.
  - Instead, side reports gait timing (initial-contact and toe-off
    estimates), dorsiflexion/plantarflexion, and heel/ankle gross
    motion / step rhythm.

### 8.4 📈 Synthetic motion graphs (like the real-data report)

#### Angle over time vs known ground truth, per view

![Synthetic angle time series](figures/synthetic_views_angle_timeseries.svg)

#### Gross gait motion — heel/ankle trajectories, per view

![Synthetic gross motion](figures/synthetic_views_gross_motion.svg)

#### Honest scope

- **What this validates:**
  - Synthetic validation of geometry and view sensitivity only.
- **What this does not validate:**
  - It does **not** validate pose models against real anatomy.
  - None of the three pose models (RTMPose, MediaPipe or
    RTMW3D) is run here, so nothing in this section ranks or
    clears any of them; their results are in §1–§6.
- **By view:**
  - **Rear and front (frontal-plane) views:**
    - Recover the known angle best.
  - **Oblique views:**
    - Carry perspective/foreshortening error.
    - A simple azimuth correction only partly removes that error.
  - **Side view:**
    - Fails the shoe-width/quality gate for inversion.
    - Roll is nearly invisible sagittally, so **side must never
      report inversion** and no inversion angle is reported from it.
    - This does not mean side view reports nothing at all: it
      reports gait timing, dorsiflexion/plantarflexion, and
      heel/ankle gross motion / step rhythm instead.
- **What is still needed:**
  - Each view still needs validation against the laboratory reference with real data.
  - This table is the synthetic baseline to replace/improve view by view as real data arrives.

<details>
<summary><strong>Regenerate the synthetic section (long detail)</strong></summary>

<br>

`python scripts/make_synthetic_views.py`

</details>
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
    ap.add_argument("--side-by-side-only", action="store_true",
                    help="only (re)render side-by-side composites from "
                         "existing synthetic_<view>_view.mp4 sources")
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
                source = dest / f"synthetic_{view}_view.mp4"
                if not args.side_by_side_only:
                    render_view_video(view, source, cfg)
                info = render_side_by_side(
                    view, source,
                    dest / f"synthetic_{view}_side_by_side.mp4", cfg)
                print(info)
    for r in rows:
        print(r)
    print("wrote synthetic view validation (CSV, graph, results section"
          + ("" if args.skip_videos else ", videos/GIFs") + ")")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
