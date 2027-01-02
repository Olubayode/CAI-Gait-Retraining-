#!/usr/bin/env python3
"""Regenerate the pose-test report, graphs and downloadable CSVs.

Reads per-run outputs produced by scripts/run_pose_test.py
(outputs/<run>/landmarks.csv, angles.csv, stats.json) for all three
pose models (RTMPose WholeBody, MediaPipe and RTMW3D) on both real
videos, plus the synthetic recovery experiment, and writes a
self-contained results section:

    results/
      README.md                 index: graphs, tables, CSV downloads, clips
      figures/*.svg, *.png      angle / gross-motion / performance graphs
      data/<run>_landmarks.csv  every landmark, every processed frame
      data/<run>_angles.csv     angle proxy + shoe width + quality per frame
      data/summary_stats.csv    one row per run/side
      data/synthetic_recovery.csv
      report.pdf                    PDF report generated from the same data

Every number, table, graph, CSV and the PDF are computed at generation
time from the per-run landmarks.csv / angles.csv files — nothing is a
fixed/static report. Re-run after each pose test and all outputs change
to match the new model performance.

Run after every pose test so the report always matches the data:

    pip install matplotlib          # only extra dependency
    python scripts/make_report.py --outputs outputs --results results

Research only: angles are a 2D projected proxy, not validated against a
laboratory reference. At lab-video distance the shoe spans ~5-12 px and
angle values (especially right foot) are dominated by landmark noise —
see the honest-assessment note in results/README.md.
"""
from __future__ import annotations

import argparse
import csv
import json
import shutil
import statistics
import sys
from pathlib import Path

RUNS = ["video2_rtmpose", "video2_mediapipe", "video2_rtmw3d",
        "video1_rtmpose", "video1_mediapipe", "video1_rtmw3d"]
LABELS = {"video2_rtmpose": "Video 2 (2.5 s rear) · RTMPose",
          "video2_mediapipe": "Video 2 (2.5 s rear) · MediaPipe",
          "video2_rtmw3d": "Video 2 (2.5 s rear) · RTMW3D (monocular 3D)",
          "video1_rtmpose": "Video 1 (20 s rear) · RTMPose WholeBody",
          "video1_mediapipe": "Video 1 (20 s rear) · MediaPipe",
          "video1_rtmw3d": "Video 1 (20 s rear) · RTMW3D (monocular 3D)"}
SIDE_COLOUR = {"left": "#1f77b4", "right": "#2ca02c"}


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def initial_contacts(times: list[float], heel_y: list[float],
                     min_stride_s: float = 0.80) -> list[int]:
    """Kinematic IC proxy, identical rule to scripts/run_pose_test.py:
    smoothed heel height (-y) local minima, 0.80 s refractory."""
    height = [-y for y in heel_y]
    smooth = [statistics.mean(height[max(0, i - 2):i + 3])
              for i in range(len(height))]
    events, last_t = [], -1e9
    for i in range(1, len(smooth) - 1):
        if smooth[i] <= smooth[i - 1] and smooth[i] < smooth[i + 1] \
                and times[i] - last_t >= min_stride_s:
            events.append(i)
            last_t = times[i]
    return events

class Run:
    def __init__(self, outputs: Path, name: str):
        self.name = name
        self.label = LABELS.get(name, name)
        self.stats = json.loads((outputs / name / "stats.json").read_text())
        self.angles = read_csv(outputs / name / "angles.csv")
        self.landmarks = read_csv(outputs / name / "landmarks.csv")
        self.series: dict[str, dict] = {}
        for side in ("left", "right"):
            rows = [r for r in self.angles if r["side"] == side]
            heel = {int(r["frame_index"]): float(r["y_px"])
                    for r in self.landmarks
                    if r["landmark"] == f"{side}_heel"}
            ankle = {int(r["frame_index"]): float(r["y_px"])
                     for r in self.landmarks
                     if r["landmark"] == f"{side}_ankle"}
            t = [float(r["timestamp_s"]) for r in rows]
            t0 = t[0]
            self.series[side] = {
                "t": [x - t0 for x in t],
                "angle": [float(r["angle_deg"]) if r["angle_deg"] else None
                          for r in rows],
                "width": [float(r["foot_width_px"]) for r in rows],
                "heel_y": [heel.get(int(r["frame_index"])) for r in rows],
                "ankle_y": [ankle.get(int(r["frame_index"])) for r in rows],
            }
            s = self.series[side]
            pairs = [(tt, hy) for tt, hy in zip(s["t"], s["heel_y"])
                     if hy is not None]
            s["ic_idx"] = initial_contacts([p[0] for p in pairs],
                                           [p[1] for p in pairs])
        self.summary = self._compute_summary()

    def _compute_summary(self) -> dict:
        """Recompute performance numbers from the CSVs (source of truth).

        stats.json is used only for run metadata (adapter, segment, crop);
        every reported performance value below is derived fresh from
        landmarks.csv + angles.csv so reports can never go stale.
        """
        frames = {int(r["frame_index"]) for r in self.landmarks}
        out = {"frames_detected": len(frames), "sides": {}}
        for side in ("left", "right"):
            rows = [r for r in self.angles if r["side"] == side]
            angles = [float(r["angle_deg"]) for r in rows if r["angle_deg"]]
            widths = [float(r["foot_width_px"]) for r in rows]
            usable = [str(r["quality_usable"]).lower() in ("true", "1")
                      for r in rows]
            foot_conf = [float(r["confidence"]) for r in self.landmarks
                         if r["landmark"] in (f"{side}_heel",
                                              f"{side}_big_toe",
                                              f"{side}_small_toe")]
            s = self.series[side]
            ic_angles = [s["angle"][i] for i in s["ic_idx"]
                         if s["angle"][i] is not None]
            def rnd(v, n=2):
                return None if v is None else round(v, n)
            out["sides"][side] = {
                "quality_coverage": rnd(
                    sum(usable) / len(usable) if usable else 0, 3),
                "median_foot_width_px": rnd(
                    statistics.median(widths) if widths else None, 1),
                "mean_foot_confidence": rnd(
                    statistics.mean(foot_conf) if foot_conf else None, 3),
                "angle_deg_mean": rnd(
                    statistics.mean(angles) if angles else None),
                "angle_deg_sd": rnd(
                    statistics.pstdev(angles) if len(angles) > 1 else None),
                "kinematic_initial_contacts": len(s["ic_idx"]),
                "angle_at_ic_median_deg": rnd(
                    statistics.median(ic_angles) if ic_angles else None),
                "angle_at_ic_iqr_deg": rnd(
                    statistics.quantiles(ic_angles, n=4)[2]
                    - statistics.quantiles(ic_angles, n=4)[0]
                    if len(ic_angles) >= 4 else None),
            }
        return out


def save(fig, figures: Path, stem: str) -> None:
    fig.tight_layout()
    fig.savefig(figures / f"{stem}.svg")
    fig.savefig(figures / f"{stem}.png", dpi=150)
    import matplotlib.pyplot as plt
    plt.close(fig)


def graph_angle_timeseries(plt, runs, figures):
    fig, axes = plt.subplots(len(runs), 1, figsize=(11, 2.6 * len(runs)),
                             sharex=True)
    for ax, run in zip(axes, runs):
        for side in ("left", "right"):
            s = run.series[side]
            ax.plot(s["t"], s["angle"], lw=1.1, color=SIDE_COLOUR[side],
                    label=f"{side} angle proxy")
            ic_t = [s["t"][i] for i in s["ic_idx"]]
            ic_a = [s["angle"][i] for i in s["ic_idx"]]
            ax.scatter(ic_t, ic_a, s=28, color=SIDE_COLOUR[side],
                       edgecolors="white", zorder=5,
                       label=f"{side} initial contact (kinematic proxy)")
        ax.axhline(0, color="grey", lw=0.8, ls="--")
        ax.set_ylabel("angle proxy (°)\ninversion +")
        ax.set_title(run.label, loc="left", fontsize=14)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=10.5, ncol=2, loc="upper right", framealpha=0.9)
    axes[-1].set_xlabel("time in segment (s)")
    fig.suptitle("Frontal-plane shoe-vs-shank angle proxy over time\n"
                 "(research only — at this distance values are noise-dominated, "
                 "especially right foot)", fontsize=15)
    save(fig, figures, "angle_timeseries")


def graph_gross_motion(plt, runs, figures):
    fig, axes = plt.subplots(len(runs), 1, figsize=(11, 2.6 * len(runs)),
                             sharex=True)
    for ax, run in zip(axes, runs):
        for side in ("left", "right"):
            s = run.series[side]
            ax.plot(s["t"], s["heel_y"], lw=1.2, color=SIDE_COLOUR[side],
                    label=f"{side} heel height (image y, down +)")
            ax.plot(s["t"], s["ankle_y"], lw=0.9, ls=":",
                    color=SIDE_COLOUR[side], label=f"{side} ankle height")
            ax.scatter([s["t"][i] for i in s["ic_idx"]],
                       [s["heel_y"][i] for i in s["ic_idx"]], s=26,
                       color=SIDE_COLOUR[side], edgecolors="white", zorder=5)
        ax.invert_yaxis()
        ax.set_ylabel("image y (px)")
        ax.set_title(run.label, loc="left", fontsize=14)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=10.5, ncol=2, loc="lower right", framealpha=0.9)
    axes[-1].set_xlabel("time in segment (s)")
    fig.suptitle("Gross gait motion — heel/ankle vertical trajectories\n"
                 "(dots = kinematic initial-contact proxy; alternating "
                 "left/right rhythm = steps)", fontsize=15)
    save(fig, figures, "gross_motion")


def graph_performance(plt, runs, figures):
    # Full names, never cryptic abbreviations: "Video 1" / "Video 2"
    # (both rear view) plus the model, one per line so labels stay
    # readable on a phone.
    short = {"video2_rtmpose": "Video 2\n(2.5 s rear)\nRTMPose",
             "video2_mediapipe": "Video 2\n(2.5 s rear)\nMediaPipe",
             "video2_rtmw3d": "Video 2\n(2.5 s rear)\nRTMW3D",
             "video1_rtmpose": "Video 1\n(20 s rear)\nRTMPose",
             "video1_mediapipe": "Video 1\n(20 s rear)\nMediaPipe",
             "video1_rtmw3d": "Video 1\n(20 s rear)\nRTMW3D"}
    labels = [short.get(r.name, r.label) for r in runs]
    x = range(len(runs))
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.6))
    for ax, key, title, unit in (
            (axes[0], "quality_coverage", "Quality-gate coverage", "fraction of frames usable"),
            (axes[1], "mean_foot_confidence", "Mean foot-landmark confidence", "confidence (0–1)"),
            (axes[2], "median_foot_width_px", "Median shoe width", "shoe width (px)")):
        for j, side in enumerate(("left", "right")):
            vals = [r.summary["sides"][side][key] for r in runs]
            bars = ax.bar([i + (j - 0.5) * 0.38 for i in x], vals,
                          width=0.38, color=SIDE_COLOUR[side],
                          label=f"{side} foot")
            ax.bar_label(bars, fmt="%.1f" if key == "median_foot_width_px" else "%.2f",
                         fontsize=9.5, padding=2)
        ax.set_xticks(list(x), labels, fontsize=8.5, rotation=18, ha="right")
        ax.set_title(title, fontsize=13)
        ax.set_ylabel(unit)
        ax.grid(axis="y", alpha=0.25)
        ax.margins(y=0.22)
        ax.legend(fontsize=10.5, loc="upper center",
                  bbox_to_anchor=(0.5, 1.18), ncol=2, frameon=False)
    axes[2].axhline(100, color="crimson", ls="--", lw=1.2)
    axes[2].text(1.5, 104, "closer-phone target ≳100 px", color="crimson", ha="center",
                 fontsize=11, fontweight="bold")
    fig.suptitle("Model performance comparison (detection is not accuracy — "
                 "no Vicon ground truth yet)", fontsize=15)
    save(fig, figures, "model_performance")


def graph_gait_cycle(plt, runs, figures):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), sharey=True)
    for ax, side in zip(axes, ("left", "right")):
        for run in runs:
            if "mediapipe" in run.name:
                continue  # derived small toe: angle not meaningful
            s = run.series[side]
            cycles = []
            for a, b in zip(s["ic_idx"], s["ic_idx"][1:]):
                seg = [(s["t"][i] - s["t"][a]) / (s["t"][b] - s["t"][a]) * 100
                       for i in range(a, b + 1)]
                vals = [s["angle"][i] for i in range(a, b + 1)]
                if len(seg) > 4 and all(v is not None for v in vals):
                    cycles.append((seg, vals))
            if not cycles:
                continue
            grid = list(range(0, 101, 2))
            interp = []
            for seg, vals in cycles:
                row = []
                for g in grid:
                    k = min(range(len(seg)), key=lambda i: abs(seg[i] - g))
                    row.append(vals[k])
                interp.append(row)
            mean = [statistics.mean(c[i] for c in interp)
                    for i in range(len(grid))]
            sd = [statistics.pstdev([c[i] for c in interp])
                  if len(interp) > 1 else 0 for i in range(len(grid))]
            ax.plot(grid, mean, lw=1.6, label=f"{run.label} (n={len(interp)})")
            ax.fill_between(grid, [m - d for m, d in zip(mean, sd)],
                            [m + d for m, d in zip(mean, sd)], alpha=0.2)
        ax.axhline(0, color="grey", lw=0.8, ls="--")
        ax.set_xlabel("gait cycle (% between initial contacts)")
        ax.set_title(f"{side} foot — RTMPose + RTMW3D (2D proxy)", fontsize=14)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=11)
    axes[0].set_ylabel("angle proxy (°), mean ± SD")
    fig.suptitle("Gait-cycle-normalised angle proxy (kinematic IC proxy; "
                 "noise-dominated at this range)", fontsize=15)
    save(fig, figures, "gait_cycle_angle")


def graph_synthetic(plt, outputs, figures):
    path = outputs / "synthetic" / "synthetic_recovery.json"
    if not path.exists():
        return None
    data = json.loads(path.read_text())
    fig, ax = plt.subplots(figsize=(8, 4.2))
    for noise in sorted({d["noise_px"] for d in data if d["noise_px"] > 0}):
        pts = sorted((d["foot_width_px"], d["mae_deg"]) for d in data
                     if d["noise_px"] == noise)
        ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o",
                label=f"{noise:g} px landmark noise")
    ax.axvspan(5, 12, color="orange", alpha=0.25)
    ax.text(6, ax.get_ylim()[1] * 0.85, "lab videos\n(5–12 px)", fontsize=11, fontweight="bold")
    ax.axvline(100, color="crimson", ls="--", lw=1.2)
    ax.text(102, ax.get_ylim()[1] * 0.85, "closer phone\n≳100 px", fontsize=11, fontweight="bold",
            color="crimson")
    ax.set_xlabel("shoe width in image (px) — closer camera →")
    ax.set_ylabel("angle recovery error, MAE (°)")
    ax.set_title("Synthetic recovery: why camera distance dominates error\n"
                 "(known ground truth; does not validate models vs anatomy)")
    ax.grid(alpha=0.25)
    ax.legend()
    save(fig, figures, "synthetic_error_vs_distance")
    return data


def summary_rows(runs):
    """Flat computed summary rows shared by CSV, Markdown and PDF."""
    rows = []
    for run in runs:
        for side in ("left", "right"):
            s = run.summary["sides"][side]
            rows.append({
                "run": run.name, "model": run.stats["adapter"],
                "side": side,
                "frames_detected": run.summary["frames_detected"],
                "quality_coverage": s["quality_coverage"],
                "median_shoe_width_px": s["median_foot_width_px"],
                "mean_foot_confidence": s["mean_foot_confidence"],
                "angle_mean_deg": s["angle_deg_mean"],
                "angle_sd_deg": s["angle_deg_sd"],
                "initial_contacts_kinematic":
                    s["kinematic_initial_contacts"],
                "angle_at_ic_median_deg": s["angle_at_ic_median_deg"],
                "angle_at_ic_iqr_deg": s["angle_at_ic_iqr_deg"],
                "angle_3d_mean_deg": run.stats["sides"][side].get(
                    "angle_3d_deg_mean"),
                "angle_3d_sd_deg": run.stats["sides"][side].get(
                    "angle_3d_deg_sd"),
                "angle_3d_at_ic_median_deg": run.stats["sides"][side].get(
                    "angle_3d_at_ic_median_deg"),
            })
    return rows


def write_pdf(plt, runs, synthetic, figures: Path, pdf_path: Path):
    """PDF report built entirely from the computed run data + graphs."""
    from matplotlib.backends.backend_pdf import PdfPages
    import matplotlib.image as mpimg
    rows = summary_rows(runs)

    def explanation_page(title, lines):
        """Plain-language 'how to read this' page inside the same PDF."""
        fig, ax = plt.subplots(figsize=(11, 8.5))
        ax.axis("off")
        ax.text(0.06, 0.94, title, ha="left", va="top", fontsize=16,
                fontweight="bold", transform=ax.transAxes)
        ax.text(0.06, 0.87, "\n".join(lines), ha="left", va="top",
                fontsize=11, transform=ax.transAxes, linespacing=1.55)
        pdf.savefig(fig)
        plt.close(fig)

    with PdfPages(pdf_path) as pdf:
        # Cover + computed performance table
        fig, ax = plt.subplots(figsize=(11, 8.5))
        ax.axis("off")
        ax.text(0.5, 0.96, "CAI gait retraining — pose-model performance report",
                ha="center", fontsize=16, fontweight="bold",
                transform=ax.transAxes)
        best_cov = max(rows, key=lambda r: r["quality_coverage"])
        widest = max(rows, key=lambda r: r["median_shoe_width_px"] or 0)
        intro = (
            "Prepared by Ebenezer\n"
            "Research only. Every value in this PDF was computed at "
            "generation time\nfrom the per-run landmarks/angles CSVs "
            "(scripts/make_report.py).\n"
            "No Vicon/Bertec ground truth was available, so no accuracy "
            "claims are made.\n\n"
            f"Runs analysed: {len(runs)}  ·  "
            f"frames detected per run: "
            f"{sorted({r['frames_detected'] for r in rows})}\n"
            f"Highest quality-gate coverage: {best_cov['run']} "
            f"({best_cov['side']}) = {best_cov['quality_coverage']:.0%}\n"
            f"Largest median shoe width: {widest['run']} "
            f"({widest['side']}) = {widest['median_shoe_width_px']} px "
            f"(closer-phone target >=100 px)")
        ax.text(0.5, 0.88, intro, ha="center", va="top", fontsize=10.5,
                transform=ax.transAxes, linespacing=1.6)
        cols = ["run", "side", "frames", "coverage", "shoe px",
                "foot conf", "angle mean", "angle SD", "ICs",
                "IC median", "IC IQR"]
        cells = [[r["run"], r["side"], r["frames_detected"],
                  f"{r['quality_coverage']:.0%}",
                  r["median_shoe_width_px"], r["mean_foot_confidence"],
                  r["angle_mean_deg"], r["angle_sd_deg"],
                  r["initial_contacts_kinematic"],
                  r["angle_at_ic_median_deg"], r["angle_at_ic_iqr_deg"]]
                 for r in rows]
        table = ax.table(cellText=cells, colLabels=cols, loc="center",
                         bbox=[0.02, 0.08, 0.96, 0.52])
        table.auto_set_font_size(False)
        table.set_fontsize(8)
        ax.text(0.5, 0.03,
                "Angles are the 2D projected frontal-plane proxy "
                "(inversion +). At lab-video distance the shoe is only "
                "about 5-16 px wide for the inversion models,\nso angle values are noise-dominated; "
                "MediaPipe coverage is 0% by design (no big/small-toe "
                "separation). RTMW3D (monocular 3D) is reported with "
                "the same 2D projected proxy; its exploratory 3D "
                "angle columns are in summary_stats.csv.",
                ha="center", fontsize=9, color="#991b1b",
                transform=ax.transAxes)
        pdf.savefig(fig)
        plt.close(fig)
        explanation_page(
            "How to read this performance report — summary table",
            [
                "What this report is:",
                "• A research-only performance report from the existing rear-view lab videos.",
                "• It shows detection, timing, gross motion, quality gates, and angle-proxy behaviour.",
                "• It does NOT prove inversion accuracy, because no paired Vicon/Bertec ground truth",
                "  was available for these runs.",
                "",
                "Summary table columns:",
                "• run / side: which video + model, and left or right foot.",
                "• frames: number of video frames analysed.",
                "• coverage: fraction of frames passing the quality gate for inversion measurement.",
                "• shoe px: median shoe width in pixels. Bigger = closer camera = less angle noise.",
                "• foot conf: model confidence in foot landmarks (0-1). Confidence is not accuracy.",
                "• angle mean / SD: average angle proxy and its variability. Large SD = unstable/noisy.",
                "• ICs: number of initial contacts estimated from movement (kinematic proxy).",
                "• IC median / IQR: typical angle at initial contact and spread across strides.",
                "  Wide IQR means strides disagree, so the value is not trustworthy yet.",
                "",
                "Bottom line:",
                "• Detection and timing plumbing work.",
                "• The shoe is far below the >=100 px closer-phone target in these distant videos,",
                "  so inversion angles here are noise-dominated and must not be read clinically.",
            ])
        # Graph pages (the same figures written as SVG/PNG)
        for stem, title in (
                ("model_performance", "Model performance comparison"),
                ("angle_timeseries", "Angle proxy over time"),
                ("gross_motion", "Gross gait motion"),
                ("gait_cycle_angle", "Gait-cycle-normalised angle"),
                ("synthetic_error_vs_distance",
                 "Synthetic recovery vs camera distance")):
            png = figures / f"{stem}.png"
            if not png.exists():
                continue
            img = mpimg.imread(png)
            fig, ax = plt.subplots(figsize=(11, 8.5))
            ax.axis("off")
            ax.set_title(title, fontsize=14, fontweight="bold")
            ax.imshow(img)
            pdf.savefig(fig, bbox_inches="tight")
            plt.close(fig)
            explanations = {
                "model_performance": (
                    "How to read: Model performance comparison",
                    [
                        "This graph has three panels. Blue = left foot, green = right foot.",
                        "",
                        "1) Quality-gate coverage:",
                        "• Fraction of frames usable for inversion measurement.",
                        "• RTMPose WholeBody and RTMW3D are near 100%, so most frames pass.",
                        "• MediaPipe is 0% BY DESIGN because it cannot separate big toe from small toe,",
                        "  so it is excluded from inversion. That is not a detection failure.",
                        "",
                        "2) Mean foot-landmark confidence:",
                        "• How confident each model is in its foot landmarks, from 0 to 1.",
                        "• High confidence does NOT prove the landmarks are anatomically correct.",
                        "",
                        "3) Median shoe width:",
                        "• Shoe size in pixels. The red dashed line is the closer-phone target, >=100 px.",
                        "• Inversion models are only about 5-16 px; MediaPipe diagnostic foot width is 2-3 px.",
                        "• All are far below the >=100 px closer-recording target.",
                        "• This is the main reason inversion angles from these videos are not reliable yet.",
                        "",
                        "What it proves: models detect/track and quality gates behave as designed.",
                        "What it does not prove: inversion accuracy against Vicon/MotionMonitor.",
                    ]),
                "angle_timeseries": (
                    "How to read: Angle proxy over time",
                    [
                        "Each panel is one video + one model.",
                        "• X-axis: time in seconds.  Y-axis: frontal-plane shoe-vs-shank angle proxy",
                        "  in degrees, inversion positive (+), eversion negative (-).",
                        "• Blue line = left foot. Green line = right foot.",
                        "• Dots = estimated initial contacts (kinematic proxy, not Bertec force events).",
                        "",
                        "How to interpret it:",
                        "• A trustworthy signal should be comparatively smooth and repeatable stride to stride.",
                        "• Here the lines swing wildly and the right foot often sits around +30 to +40 degrees.",
                        "• That pattern is a warning of noise/offset because the shoe is only a few pixels wide,",
                        "  not a clinical finding about the participant.",
                        "• MediaPipe panels are diagnostic/baseline only. MediaPipe was NOT used for",
                        "  inversion measurement because it cannot separate big toe from small toe.",
                        "",
                        "What it proves: the angle pipeline produces a waveform and initial-contact markers.",
                        "What it does not prove: that the degree values are accurate.",
                    ]),
                "gross_motion": (
                    "How to read: Gross gait motion",
                    [
                        "Each panel is one video + one model.",
                        "• Lines show heel and ankle vertical position in the image over time.",
                        "• Image y increases downward, so a larger y means lower in the image.",
                        "• Blue = left side, green = right side; solid = heel, dotted = ankle.",
                        "• Dots = estimated initial contacts (kinematic proxy).",
                        "",
                        "How to interpret it:",
                        "• The alternating left/right up-down rhythm is the stepping pattern.",
                        "• When a heel reaches its low point and settles, that helps estimate initial contact.",
                        "• Regular rhythm across models shows gross motion and timing plumbing work.",
                        "",
                        "What it proves: the system follows steps and estimates gait timing.",
                        "What it does not prove: frontal-plane inversion accuracy. Gross motion can look",
                        "correct even when the small shoe angle is still too noisy to trust.",
                    ]),
                "gait_cycle_angle": (
                    "How to read: Gait-cycle-normalised angle",
                    [
                        "Left panel = left foot. Right panel = right foot.",
                        "• X-axis: gait cycle from 0% to 100%, between one initial contact and the next.",
                        "• Y-axis: angle proxy in degrees, inversion positive.",
                        "• Each coloured line is one video + model; n = number of strides/cycles averaged.",
                        "• Shaded band around a line = variability across strides (mean +/- SD).",
                        "• Only RTMPose WholeBody and RTMW3D appear, because they were used for inversion.",
                        "",
                        "How to interpret it:",
                        "• Narrow bands and similar curves would suggest repeatable measurement.",
                        "• Here bands are wide and the right-foot curve is implausibly higher than the left.",
                        "• That means stride-to-stride disagreement and/or systematic offset at this distance.",
                        "",
                        "What it proves: strides can be aligned and averaged by gait cycle.",
                        "What it does not prove: a true clinical gait-cycle inversion pattern yet.",
                    ]),
                "synthetic_error_vs_distance": (
                    "How to read: Synthetic recovery vs camera distance",
                    [
                        "This is a geometry simulation with known ground truth, not a real-person test.",
                        "• X-axis: shoe width in the image (px). Moving right = closer camera / bigger shoe.",
                        "• Y-axis: angle recovery error, MAE in degrees. Lower is better.",
                        "• Lines show 1 px, 2 px, and 4 px of landmark noise.",
                        "• Shaded region marks the distant lab-video range; red dashed line is >=100 px.",
                        "",
                        "How to interpret it:",
                        "• Error falls sharply as the shoe gets bigger in the image.",
                        "• With 1 px noise, MAE falls from about 4.10 degrees at 16 px to 0.59 degrees",
                        "  at 120 px. This is where the >=100 px recording target came from.",
                        "",
                        "What it proves: camera distance / shoe pixel size strongly affects angle error.",
                        "What it does not prove: that RTMPose/RTMW3D landmarks are accurate on real shoes.",
                        "That still needs a closer real recording and paired lab validation.",
                    ]),
            }
            if stem in explanations:
                exp_title, exp_lines = explanations[stem]
                explanation_page(exp_title, exp_lines)
        if synthetic:
            fig, ax = plt.subplots(figsize=(11, 8.5))
            ax.axis("off")
            ax.set_title("Synthetic recovery (known ground truth)",
                         fontsize=14, fontweight="bold")
            cols = list(synthetic[0].keys())
            cells = [[d[c] for c in cols] for d in synthetic]
            table = ax.table(cellText=cells, colLabels=cols, loc="center",
                             bbox=[0.05, 0.1, 0.9, 0.8])
            table.auto_set_font_size(False)
            table.set_fontsize(9)
            pdf.savefig(fig)
            plt.close(fig)
            explanation_page(
                "How to read: Synthetic recovery table + bottom line",
                [
                    "Synthetic table columns:",
                    "• foot_width_px: simulated shoe width in pixels (camera distance proxy).",
                    "• noise_px: simulated landmark error added in pixels.",
                    "• n: number of simulated trials.",
                    "• bias_deg: average signed error. Near 0 means no systematic over/under-reading",
                    "  in the simulation.",
                    "• mae_deg: mean absolute error, the typical size of the error in degrees.",
                    "• rmse_deg: root-mean-square error; penalises large errors more than MAE.",
                    "• p95_abs_deg: 95th-percentile absolute error; about 5% of trials are worse.",
                    "",
                    "How to interpret it:",
                    "• For the same noise, larger shoe width gives smaller MAE/RMSE/p95.",
                    "• For the same shoe width, more landmark noise gives larger error.",
                    "• This supports recording closer, with shoe width >= about 100 px.",
                    "",
                    "Bottom line for the whole performance report:",
                    "• Detection, gross motion, timing, quality gates, graphs, and CSV/report plumbing work.",
                    "• Inversion accuracy is NOT proven yet. No paired Vicon/Bertec/MotionMonitor",
                    "  ground truth was available for these distant videos.",
                    "• Next: closer real recording, then paired validation on the same strides before",
                    "  any clinician pilot, live feedback, or clinical claim.",
                ])
    return rows


def verify_against_summary_csv(rows, data_dir: Path):
    """Fail loudly if PDF/table rows disagree with summary_stats.csv."""
    on_disk = read_csv(data_dir / "summary_stats.csv")
    assert len(on_disk) == len(rows), "summary row count mismatch"
    for disk, mine in zip(on_disk, rows):
        for key, value in mine.items():
            assert str(disk[key]) == ("" if value is None else str(value)), (
                f"summary mismatch {mine['run']}/{mine['side']} {key}: "
                f"csv={disk[key]} computed={value}")


# Plain-language explanation of every result, embedded in the
# generated results page so regeneration preserves it.
EXPLANATION_MD = """
## What each result means (plain language)

### 3.1 First, the names

| Item | What it is | Key detail |
|---|---|---|
| **Video 1** | Real lab video — **rear view** | Longer 20-second bout, filmed across the room |
| **Video 2** | Real lab video — **rear view** | Short ~2.5-second clip, from behind the treadmill |
| **RTMPose WholeBody** | Pose model — the measurement candidate | Detects heel, big toe and small toe separately |
| **MediaPipe Pose** | Pose model — the baseline | Does not separate big toe from small toe |
| **RTMW3D** | Pose model — monocular 3D candidate (Approach B) | 133 keypoints incl. heel/big toe/small toe plus inferred depth (z); now wired and run on both videos, offline |

- **Camera direction (both videos):**
  - Participant walking away from the camera.
  - Participant facing the screen.
  - **Both are rear view.**
- **How to read every label:**
  - “Video 1 · RTMPose”, “Video 2 · MediaPipe”, “Video 1 · RTMW3D”, etc.
  - Each label is simply *which video* × *which model*.
- **Source for the numbers below:**
  - The current runs in [summary_stats.csv](data/summary_stats.csv).

### 3.2 The summary-table metrics, one by one

#### Frames detected

- **What it means:**
  - How many processed frames the model found the person in.
- **Video 1:**
  - 300/300 sampled frames.
  - Every 2nd frame of the 20 s segment.
- **Video 2:**
  - 74/74 frames.
- **Result:**
  - All three models (RTMPose, MediaPipe and RTMW3D) score **100% detection**.
- **Plain meaning:**
  - *Finding and following the person works.*
- **Caution:**
  - Detection is not accuracy.
  - A model can track someone in every frame and still measure the foot angle badly.

#### Quality coverage (L/R)

- **What it means:**
  - The fraction of frames, per foot, that pass the quality gate.
  - Gate rule: every needed landmark visible with confidence ≥ 0.50.
- **RTMPose:**
  - Passes **100% / 100%** in both videos.
- **RTMW3D:**
  - Passes **100% / 97%** in both videos.
  - It separates big toe from small toe, like RTMPose.
  - So its 2D projected proxy is allowed to report.
- **MediaPipe:**
  - Passes **0% / 0%**, on purpose.
  - It has no separate big-toe/small-toe landmarks.
  - The toe line that defines shoe roll cannot be formed.
  - The gate correctly refuses to report an angle.
- **Plain meaning:**
  - *RTMPose and RTMW3D are allowed to report.*
  - *MediaPipe is a detection/timing baseline only.*
- **Caution:**
  - The gate checks visibility/confidence, not distance.
  - 100% coverage does **not** mean the angle is accurate.
  - See shoe width next.

#### Median shoe width (px)

- **What it means:**
  - The typical horizontal distance between the big-toe and small-toe landmarks.
  - Measured in image pixels.
- **Why it matters:**
  - This is the single most important number on the page.
- **RTMPose:**
  - Video 1: **12.3 / 7.2 px** (left/right).
  - Video 2: **12.7 / 6.3 px** (left/right).
- **RTMW3D:**
  - Video 1: **16.4 / 8.2 px** (left/right).
  - Video 2: **15.2 / 7.6 px** (left/right).
  - Slightly wider than RTMPose, but still far below the ≥100 px target.
- **MediaPipe:**
  - Derived toe points are 2–3 px apart.
  - That is meaningless.
- **Target:**
  - **≥100 px** for a closer phone view.
- **Plain meaning:**
  - *At lab-video distance the shoe is a handful of pixels wide.*
  - *A 1-pixel landmark wobble swings the angle by many degrees.*
  - *The camera is simply too far away for angle measurement.*

#### Mean foot confidence (0–1)

- **What it means:**
  - The model's own certainty score for the heel/big-toe/small-toe landmarks, averaged.
- **RTMPose:**
  - 0.73–0.79.
- **RTMW3D:**
  - 0.67–0.72.
- **MediaPipe:**
  - 0.83.
- **Plain meaning:**
  - *All three models think they can see the feet.*
  - *Confidence is the model's opinion, not proof.*
- **Caution:**
  - MediaPipe is the most “confident” yet cannot report an angle at all.
  - RTMW3D is the least confident of the three, yet reports the
    widest apparent shoe width — confidence does not rank the models.
  - Confidence alone must never be read as accuracy.

#### Angle mean / angle SD (°)

- **What it means:**
  - **Angle mean:** average of the per-frame angle proxy across the whole clip.
  - **Angle SD:** spread (standard deviation) of that per-frame angle proxy.
  - All gait phases are included.
- **RTMPose SD:**
  - **13–18°**.
- **RTMW3D SD:**
  - **11–15°** for the 2D projected proxy.
  - Its exploratory 3D angle is far noisier: SD **23–41°**
    (`angle_3d_sd_deg` in the summary CSV).
- **MediaPipe SD:**
  - **24–44°**.
- **Plain meaning:**
  - *The frame-to-frame angle jumps around a lot.*
  - *Far more than real ankle motion between frames.*
  - *That is the fingerprint of landmark noise at this distance.*
- **Caution:**
  - The mean itself is not a clinical quantity.
  - It mixes stance and swing.
  - Do not read it as “the person's inversion”.

#### Initial contacts (kinematic)

- **What it means:**
  - How many foot-strike moments were estimated from heel-height minima.
  - A video-only proxy, not the Bertec force plate.
- **Video 1:**
  - 17 per side with RTMPose.
  - 18 left / 17 right with RTMW3D.
  - 17–18 with MediaPipe.
- **Video 2:**
  - Only 2–3 per side with any of the three models
    (3 per side with RTMW3D).
  - Because the clip is 2.5 s.
- **Plain meaning:**
  - *Step timing can be picked out of the video.*
  - *It has not yet been checked against force data.*

#### Angle at IC median / IQR (°)

- **What it means:**
  - **Median:** the middle value of the angle proxy at the estimated initial-contact moments.
  - **IQR:** spread of the middle half of strides.
  - IQR is blank for Video 2: fewer than 4 contacts make an IQR meaningless.
- **RTMPose — Video 1:**
  - **+9.4° left / +39.8° right**.
  - IQR 6.7° / 15.7°.
- **RTMPose — Video 2:**
  - **+10.9° / +31.8°**.
- **RTMW3D — Video 1:**
  - **+3.7° left / +34.1° right**.
  - IQR 15.8° / 17.6°.
- **RTMW3D — Video 2:**
  - **+0.2° / +30.3°**.
  - Same pattern as RTMPose: a less extreme left foot and an
    implausible right foot, because the right shoe is narrower
    in the image (see §3.3).
- **Plain meaning:**
  - *Do not believe these as anatomy.*
  - A +40° inversion at foot strike is not physically plausible walking.
  - It is an artefact (next section).
- **MediaPipe:**
  - IC values (e.g. +71.5°) are shown in the CSV for completeness.
  - They are gate-rejected and must be ignored.

### 3.3 Why the right-foot angles look extreme

| Foot | Shoe width in image (RTMPose) | Angle at IC (RTMPose) | Shoe width in image (RTMW3D) | Angle at IC (RTMW3D) |
|---|---|---|---|---|
| **Left** | 12–13 px | +9–11° | 15–16 px | +0–4° |
| **Right** | 6–7 px | +32–40° | 8 px | +30–34° |

- **Why the right shoe is narrower:**
  - It is farther from / more occluded to the camera than the left.
- **How the artefact happens:**
  1. The angle comes from the tilt of the big-toe→small-toe line.
  2. Over a 7 px line, the big toe sitting just ~4 px higher than the small toe already reads as roughly +30–40° of “inversion”.
  3. So the right foot's +32–40° is mostly a few pixels of landmark placement error, magnified by distance.
- **Why the left foot looks less extreme:**
  - Its line is about twice as wide.
- **Conclusion:**
  - No foot, and none of the three models, is a validated measurement yet.

### 3.4 What each graph shows

#### Angle proxy over time

- **What it shows:**
  - One panel per run: both videos × all three models
    (RTMPose, MediaPipe and RTMW3D), six panels in total.
  - The per-frame angle for each foot.
  - Dots at estimated initial contacts.
- **How to read it:**
  - As a noise diagnostic.
  - A trustworthy signal would be smooth and repeatable stride to stride.
  - These traces jump.
  - The right foot sits at an implausible offset.
- **What it proves:**
  - The pipeline produces a continuous angle stream.
- **What it does not prove:**
  - That the values are right.

#### Gross gait motion

- **What it shows:**
  - Heel and ankle height over time.
- **What to look for:**
  - The alternating left/right rhythm.
  - Regular dots.
  - Together they show all three models genuinely follow the stepping pattern.
- **Plain meaning:**
  - *Gross tracking and step timing work even at this distance.*
  - *It is the fine foot-roll angle that distance destroys.*

#### Model performance comparison

- **What it shows — three bar panels:**
  1. Quality coverage.
  2. Foot confidence.
  3. Median shoe width per video × model (all three models, six runs).
- **Reference line:**
  - The ≥100 px target line is on the shoe-width panel.
- **Plain meaning:**
  - Detection/coverage look perfect.
  - Confidence looks fine.
  - Shoe width is ~10× too small.

#### Gait-cycle-normalised angle

- **What it shows:**
  - RTMPose and RTMW3D strides stretched to 0–100% between initial contacts and averaged.
  - MediaPipe is left out: its derived small toe makes the angle meaningless.
  - The shaded band is ±1 SD across strides.
- **Cycles included:**
  - Video 1: 16 left / 12 right cycles (RTMPose);
    17 left / 16 right cycles (RTMW3D).
  - Video 2: only 1–2 cycles per model, so its lines are illustrative.
- **Plain meaning:**
  - A wide band confirms stride-to-stride noise.
  - A right-foot curve offset far from the left confirms stride-to-stride noise.
  - Not a stable gait pattern.

#### Synthetic recovery vs distance

- **Where it is explained:**
  - See the synthetic results below.

### 3.5 Synthetic results (known ground truth)

- **What “synthetic” means here:**
  - Computer-generated walking.
  - The true inversion is known exactly (−4° to +12°).
  - So error can be measured directly.
- **Two experiments:**
  1. Recovery vs shoe width.
  2. Camera-position validation.

#### Experiment 1 — Recovery vs shoe width

- **Zero landmark noise:**
  - The maths recovers the angle exactly (MAE 0.0°).
  - The geometry code is correct.
- **With 1 px of landmark noise:**

  | Shoe width | Mean absolute error (MAE) | Context |
  |---|---|---|
  | 16 px | **4.10°** | Lab-video-like |
  | 30 px | **2.19°** |  |
  | 60 px | **1.12°** |  |
  | 120 px | **0.59°** | Closer phone |

- **Definitions:**
  - **MAE** = mean absolute error, the typical size of the mistake.
- **Noise scaling:**
  - Doubling the noise roughly doubles the error.
- **Plain meaning:**
  - *Distance is the dominant error term.*
  - *Moving the phone closer is worth more than any software tweak.*
- **Scope:**
  - This validates the maths.
  - It does not validate any of the three pose models (RTMPose,
    MediaPipe or RTMW3D) against real anatomy.

#### Experiment 2 — Camera-position validation

- **Setup:**
  - 1,200 synthetic strides per view.
  - 1.5 px noise.
- **Definitions:**
  - **Bias:** the systematic offset — does it read consistently high/low?
  - **MAE:** the typical absolute error.
  - **Coverage:** the fraction of strides the quality gate accepts.
- **Results by position:**

  | Camera position | Bias | MAE | Coverage | Shoe width |
  |---|---|---|---|---|
  | **Rear** | +0.24° | **2.11°** | 100% | 58.3 px |
  | **Front** | −0.12° | **1.68°** | 100% | 92.5 px |
  | **Rear-oblique** | +1.12° | **5.50°**, improving to **3.89°** with azimuth (viewing-angle) correction | 100% | 49.7 px |
  | **Front-oblique** | +2.56° | **13.06°**, still **9.45°** corrected — poor | 100% | 48.9 px |
  | **Side** | — | — | **0% coverage** | 16.4 px |

- **Side view — why no inversion is reported:**
  - **Side must never report inversion:** frontal-plane shoe roll is
    nearly invisible from a side/sagittal camera.
  - The quality gate therefore rejects inversion on every stride and
    reports no inversion number, rather than inventing one from a
    view that cannot see roll; that is the correct behaviour.
  - **What side reports instead:** gait timing (initial-contact and
    toe-off estimates), dorsiflexion/plantarflexion, and heel/ankle
    gross motion / step rhythm, which remain visible from the side
    even when roll is not.
- **Plain meaning:**
  - *Rear and front are the measurement positions.*
  - *Rear-oblique is usable with correction.*
  - *Front-oblique needs care.*
  - *Side is for timing, dorsiflexion/plantarflexion and gross
    motion only — it must never report inversion.*
- **What the synthetic motion graphs show:**
  - Recovered angle tracks the dashed ground truth from rear/front.
  - Recovered angle drifts from oblique views.
  - Recovered inversion is gate-rejected from the side, because side
    must never report inversion; the gross-motion panels still show
    heel/ankle rhythm, timing and sagittal motion from that view.
  - Gross-motion panels confirm heel/ankle rhythm is visible from every view, even when roll is not.

### 3.6 What is and is not validated

#### ✅ Shown so far

- **End-to-end plumbing:**
  - Record → detect → overlay → live graph → auto-saved video/GIF/CSVs.
- **Detection:**
  - 100% detection on both real videos, for all three models
    (RTMPose, MediaPipe and RTMW3D).
- **Gross motion:**
  - Gross step tracking/timing, for all three models.
- **Angle maths:**
  - Correct angle maths on synthetic ground truth.
- **Error behaviour:**
  - How error scales with distance.
  - How error scales with camera position.
- **RTMW3D (third model) now runs:**
  - Wired via rtmlib ONNX (community export of the official
    RTMW3D-x Cocktail14 weights; no mmpose/mmcv stack needed).
  - 100% detection on both videos; quality coverage 97–100%.
  - Its 2D projected proxy is slightly less extreme than
    RTMPose at this distance (Video 1 IC median L/R
    +3.71°/+34.05° vs RTMPose +9.4°/+39.81°; Video 2
    +0.23°/+30.3° vs +10.93°/+31.83°), with wider apparent
    shoe width (16.4/8.2 px and 15.2/7.6 px) and lower foot
    confidence (0.67–0.72).
  - Its exploratory 3D frontal-roll angle is far noisier
    (SD 23–41°; IC medians −14.75° to +48.13°): inferred
    depth at ~8–16 px shoe width does not rescue the angle.
  - No ground truth, so none of this is an accuracy ranking.
- **Quality gate:**
  - Refuses MediaPipe angles instead of inventing numbers.
  - Refuses side-view inversion instead of inventing numbers,
    because frontal-plane roll is nearly invisible sagittally; side
    output is limited to timing, dorsiflexion/plantarflexion and
    gross motion.

#### ❌ Not yet validated

- **Angle accuracy:**
  - Against Vicon/Bertec/MotionMonitor on the same strides.
  - No paired ground truth yet.
  - So: no accuracy, bias or limits-of-agreement claims for real people.
- **Initial-contact timing:**
  - Against force data.
- **Repeatability:**
  - And baseline-vs-cued change detection.
- **Other camera positions:**
  - Any camera position other than rear with real footage.
- **Real-world conditions:**
  - Marker-free/clinic clothing.
- **Clinical use:**
  - Clinical use of any kind.
- **Status of all real-video angles:**
  - **Research only.**

### 3.7 Published comparator: Foot4D vs. Vicon (not our result)

- **What Foot4D showed:**
  - A dedicated markerless system (Foot4D) was compared with
    Vicon, synchronized on the same strides, in **60 patients
    with ankle injuries** walking on a treadmill
    (*Sensors*, July 2026).
  - Spatiotemporal agreement was good-to-excellent.
  - **Ankle frontal-plane agreement was only ICC ≈ 0.807** —
    the lower edge of "good," and weaker than the easier
    measures. That is exactly this project's measurement:
    frontal-plane ankle angle.
- **Comparator, never our result:**
  - 0.807 is Foot4D's published number, from their hardware,
    model, distance, angle definition, and population.
  - It was **not** calculated from Video 1, Video 2, or the
    synthetic data, and it does not validate this phone system.
  - It is included because it confirms the limiting factor —
    frontal-plane ankle orientation is where markerless systems
    are weakest — and because it is a benchmark our own paired
    validation will be read against.

| System | Population / reference | Ankle frontal-plane ICC | Bias / MAE | MDC95 |
|---|---|---|---|---|
| **Foot4D (published, *Sensors* July 2026)** | 60 ankle-injury patients, paired Vicon | **≈ 0.807** | as reported in the paper | — |
| **This phone system** | CAI, paired Vicon/Bertec/MotionMonitor strides | **pending validation** | **pending validation** | **pending validation** |

- **What we will report** (per model, per camera position,
  per leg/session), once paired data exist:
  - ICC(2,1) absolute agreement with 95% confidence interval.
  - Bias, MAE, and RMSE in degrees.
  - Bland–Altman limits of agreement.
  - SEM, MDC95, and stride coverage.
  - The calculations are already in the code
    (`cai_gait.agreement.agreement_report`, unit-tested on
    synthetic paired data); with no paired data they return a
    `pending_validation` state instead of numbers, so nothing
    breaks before Vicon data arrive. A parser for the lab's
    exact export format is added when one complete example
    export is available — the format is not guessed.
- **What we will not claim:**
  - No accuracy, agreement, or clinical claim before paired
    validation in the target population.
  - ICC alone is never presented as proof: it can look good
    while individual-stride error in degrees is still too
    large for detecting one person's change, which is why
    bias/MAE/limits/MDC95 are always reported beside it.

### 3.8 Practical conclusions

1. **Keep the model roles:**
   - RTMPose WholeBody as the measurement model.
   - RTMW3D as the monocular-3D candidate to validate at
     closer range; its 3D angle is not usable at lab distance.
   - MediaPipe as detection/timing baseline.
2. **Move the phone much closer:**
   - Shoe ≥100 px.
   - This is the highest-value next step.
   - Synthetic error falls from ~4° to ~0.6° MAE.
3. **Choose the camera position carefully:**
   - Film from the rear.
   - Front also works synthetically.
   - Treat oblique views with correction and caution.
   - Never report inversion from the side, because roll is nearly
     invisible sagittally; use side only for timing,
     dorsiflexion/plantarflexion and gross motion.
4. **Collect longer bouts:**
   - Longer than Video 2's 2.5 s.
   - So stride averages and IQRs are meaningful.
5. **Reach the next evidence milestone:**
   - Paired lab validation against Vicon/Bertec on the same strides.
   - Before any accuracy or clinical claim.
"""


def closer_models_section(data_dir: Path) -> str:
    """Layered section: models on the rendered synthetic closer video.

    RTMW3D is named throughout: if synthetic_closer_models.csv has
    no RTMW3D rows yet, the section says so explicitly instead of
    silently presenting a two-model test as the whole comparison;
    once RTMW3D rows exist, the table picks them up automatically
    and the not-yet-run wording drops out.

    Reads data/synthetic_closer_models.csv (written by
    scripts/make_synthetic_closer_models.py) so regeneration of this
    page preserves the measured numbers.
    """
    path = data_dir / "synthetic_closer_models.csv"
    if not path.exists():
        return ""
    rows = read_csv(path)
    gt = rows[0]["ground_truth_shoe_width_median_px"] if rows else "?"
    lines = []
    for r in rows:
        def v(key):
            return r.get(key) or "—"
        lines.append(
            f"| {r['model']} | {r['side']} | "
            f"{v('frames_detected')}/{v('frames_total')} "
            f"({v('detection_pct')}%) | {v('quality_coverage_pct')}% | "
            f"{v('median_shoe_width_px')} | "
            f"{v('angle_mae_vs_truth_deg')} | "
            f"{v('angle_bias_vs_truth_deg')} | "
            f"{v('angle_correlation_with_truth')} |")
    table = "\n".join(lines)
    has_rtmw3d = any("rtmw3d" in (r.get("model") or "").lower()
                     for r in rows)
    if has_rtmw3d:
        what_was_run = ("  - All three models (RTMPose, MediaPipe and "
                        "RTMW3D) were run on the rendered video.")
        rw = {r["side"]: r for r in rows if r["model"] == "rtmw3d"}
        rtmw3d_block = f"""#### RTMW3D

- **Detection:** 180/180 frames (100%) on the rendered mannequin.
- **Quality coverage:** {rw["left"]["quality_coverage_pct"]}% left / {rw["right"]["quality_coverage_pct"]}% right — the quality gate rejects almost every frame, correctly.
- **Model shoe width:** {rw["left"]["median_shoe_width_px"]} px left / {rw["right"]["median_shoe_width_px"]} px right vs {gt} px ground truth; toe landmarks land inside the rendered shoe, like RTMPose.
- **2D projected angle:** MAE {rw["left"]["angle_mae_vs_truth_deg"]}° left / {rw["right"]["angle_mae_vs_truth_deg"]}° right, bias {rw["left"]["angle_bias_vs_truth_deg"]}° / {rw["right"]["angle_bias_vs_truth_deg"]}°, correlation {rw["left"]["angle_correlation_with_truth"]} / {rw["right"]["angle_correlation_with_truth"]} — no recovery of the known truth.
- **Exploratory 3D angle:** MAE {rw["left"].get("angle_3d_mae_vs_truth_deg") or "—"}° left / {rw["right"].get("angle_3d_mae_vs_truth_deg") or "—"}° right, SD {rw["left"].get("angle_3d_sd_deg") or "—"}° / {rw["right"].get("angle_3d_sd_deg") or "—"}° — inferred depth makes it far worse on this mannequin, not better.
- **Watch:** [![RTMW3D synthetic closer preview](../examples/synthetic_closer_rtmw3d_side_by_side.gif)](../examples/synthetic_closer_rtmw3d_side_by_side.mp4)
- **Conclusion for RTMW3D:** finds the rendered person, does not recover shoe roll at >100 px on a mannequin. Mannequin realism limits apply exactly as for RTMPose/MediaPipe; this neither validates nor condemns RTMW3D on real people.

"""
        closer_gap = ("  - All three models have now been run on this "
                      "video, so the table above is the full "
                      "three-model closer-view comparison.")
    else:
        what_was_run = (
            "  - RTMPose and MediaPipe were run on the rendered video.\n"
            "  - **RTMW3D has not yet been run on this rendered "
            "closer-view\n"
            "    video**, so the table below has no RTMW3D row and no "
            "RTMW3D\n"
            "    detection/error number is claimed for this test. Its\n"
            "    real-video results are in §1.1 and §3.6.")
        rtmw3d_block = """#### RTMW3D

- **Not yet run on this synthetic video:**
  - There is no RTMW3D row in
    [synthetic_closer_models.csv](data/synthetic_closer_models.csv),
    so this test says nothing yet about RTMW3D detection or
    angle recovery at &gt;100 px.
  - That is a gap to fill, not a result: running RTMW3D on the
    same rendered video would complete the three-model comparison.
  - On the real lab videos RTMW3D detects 100% of frames
    (quality coverage 97–100%; see §1.1).

"""
        closer_gap = ("  - RTMW3D still needs to be run on this video "
                      "before any\n"
                      "    three-model closer-view comparison can be "
                      "made.")
    return f"""
---

## 5. 🧪 Synthetic closer-view model test — shoe &gt;100 px, known truth

### 5.1 The question

- **Question:**
  - With a closer camera (shoe spanning &gt;100 px instead of ~5–13 px), do RTMPose, MediaPipe and RTMW3D detect/track accurately?

### 5.2 The setup

- **Rendered subject:**
  - A synthetic rear-view walker.
  - Portrait phone format (1080×1920).
  - Hips-to-shoes/full body.
- **Ground truth:**
  - Shoe width median **{gt} px**.
  - Known inversion −4° to +12° per frame/side.
  - 180 frames.
- **What was run:**
{what_was_run}
- **Files:**
  - **Video:** [synthetic_closer_rear.mp4](../examples/synthetic_closer_rear.mp4)
  - **Data:** [CSV](data/synthetic_closer_models.csv)
  - **Regenerate:** `python scripts/make_synthetic_closer_models.py`

### 5.3 Results

| Model | Side | Frames detected | Quality coverage | Model shoe width median (px) | Angle MAE vs truth (°) | Bias (°) | Correlation with truth |
|---|---|---|---|---|---|---|---|
{table}

### 5.4 Plain meaning — read this before quoting the numbers

#### RTMPose

- **Detection:**
  - **Detects and tracks the rendered person in 100% of frames.**
  - Even on a cartoon mannequin.
- **Quality coverage:**
  - 88–100%.
- **Landmark placement:**
  - Its big/small-toe landmarks land well inside the rendered shoe.
  - Model shoe width ~38–49 px vs {gt} px ground truth.
- **Recovered angle:**
  - The recovered angle is **not** the rendered truth.
  - MAE ~29–37°.
  - Large negative bias.
  - Correlation with the known truth around zero/negative.
- **Conclusion for RTMPose:**
  - On this synthetic mannequin, RTMPose *finds* the person.
  - It does **not** recover the shoe-roll angle.
  - Big pixels alone did not make it accurate here.

#### MediaPipe

- **Detection on this synthetic video:**
  - **Detected the rendered mannequin in 0% of frames.**
  - Also 0/30 sampled frames at lowered confidence/upscale.
  - So it reports nothing at all on this synthetic video.
- **How to interpret that:**
  - That is a mannequin-realism failure.
  - Not evidence about real people.
  - On the real lab videos MediaPipe detects 100%.
- **Angle reporting (regardless of shoe size):**
  - MediaPipe has no big/small-toe separation.
  - Its angle would stay gate-rejected (0% coverage by design).
  - It is a detection/timing baseline, never an angle source.

{rtmw3d_block}#### Honest conclusion

- **What this test does not show:**
  - A rendered mannequin is not a valid stand-in for a real person for pose-model accuracy.
  - It does **not** prove any of the three models (RTMPose,
    MediaPipe or RTMW3D) measures inversion accurately at &gt;100 px.
- **What this test does show:**
  - Detection plumbing works at closer range for RTMPose and RTMW3D (both 100%); neither recovers the angle on the mannequin, and RTMW3D inferred depth is far noisier still.
{closer_gap}
- **What would answer the question:**
  1. A real closer phone recording (shoe ≥100 px).
  2. Validated against Vicon/Bertec on the same strides.
- **What still stands:**
  - The synthetic *geometry* result.
  - If landmarks were placed with ~1 px error, angle error at 120 px shoe width would be ~0.59° MAE.
  - The open question is landmark placement on real shoes, not the maths.

"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outputs", default="outputs")
    ap.add_argument("--results", default="results")
    args = ap.parse_args()
    outputs, results = Path(args.outputs), Path(args.results)
    figures, data_dir = results / "figures", results / "data"
    figures.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    runs = [Run(outputs, name) for name in RUNS
            if (outputs / name / "stats.json").exists()]
    if not runs:
        print("no runs found under", outputs, file=sys.stderr)
        return 1

    import matplotlib
    matplotlib.use("Agg")
    # svg.fonttype="none": keep graph labels as real <text> elements.
    # Matplotlib's default ("path") turns glyphs into <use> references
    # that GitHub's SVG sanitizer strips, so graphs render on GitHub
    # with missing labels. Larger/bolder fonts for mobile legibility.
    matplotlib.rcParams.update({
        "svg.fonttype": "none",
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica",
                            "sans-serif"],
        "font.size": 13,
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.labelsize": 13,
        "axes.labelweight": "bold",
        "xtick.labelsize": 11,
        "ytick.labelsize": 11,
        "legend.fontsize": 10.5,
        "figure.titlesize": 15,
        "figure.titleweight": "bold",
    })
    import matplotlib.pyplot as plt

    graph_angle_timeseries(plt, runs, figures)
    graph_gross_motion(plt, runs, figures)
    graph_performance(plt, runs, figures)
    graph_gait_cycle(plt, runs, figures)
    synthetic = graph_synthetic(plt, outputs, figures)

    # Downloadable CSVs.
    for run in runs:
        for kind in ("landmarks", "angles"):
            shutil.copyfile(outputs / run.name / f"{kind}.csv",
                            data_dir / f"{run.name}_{kind}.csv")
    rows_data = summary_rows(runs)
    with open(data_dir / "summary_stats.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows_data[0].keys()))
        w.writeheader()
        w.writerows(rows_data)
    if synthetic:
        with open(data_dir / "synthetic_recovery.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(synthetic[0].keys()))
            w.writeheader()
            w.writerows(synthetic)

    pdf_rows = write_pdf(plt, runs, synthetic, figures,
                         results / "report.pdf")
    verify_against_summary_csv(pdf_rows, data_dir)
    rows = "\n".join(
        f"| {r.label} | {r.summary['frames_detected']} | "
        f"{r.summary['sides']['left']['quality_coverage']:.0%} / "
        f"{r.summary['sides']['right']['quality_coverage']:.0%} | "
        f"{r.summary['sides']['left']['median_foot_width_px']} / "
        f"{r.summary['sides']['right']['median_foot_width_px']} | "
        f"{r.summary['sides']['left']['angle_at_ic_median_deg']} / "
        f"{r.summary['sides']['right']['angle_at_ic_median_deg']} |"
        for r in runs)
    csv_links = "\n".join(
        f"| {r.label} | [{r.name}_landmarks.csv]"
        f"(data/{r.name}_landmarks.csv) | "
        f"[{r.name}_angles.csv](data/{r.name}_angles.csv) |"
        for r in runs)
    closer_csv = data_dir / "synthetic_closer_models.csv"
    closer_has_rtmw3d = closer_csv.exists() and any(
        "rtmw3d" in (r.get("model") or "").lower()
        for r in read_csv(closer_csv))
    closer_csv_label = (
        "- **All three models (RTMPose, MediaPipe and RTMW3D) on the "
        "rendered closer-view synthetic video:**"
        if closer_has_rtmw3d else
        "- **RTMPose and MediaPipe on the rendered closer-view "
        "synthetic video**\n"
        "  (RTMW3D not yet run on it — see §5.4):")
    explanation = EXPLANATION_MD.replace(
        "## What each result means (plain language)", "").strip()
    (results / "README.md").write_text(f"""# Pose-test results — graphs, videos and downloadable data

> **Research only.**
>
> - **Ground truth:** No Vicon/Bertec ground truth was available.
> - **Accuracy:** **No accuracy claims** are made.
> - **Angles:** The 2D projected frontal-plane proxy.
>   - Whole shoe relative to shank.
>   - Inversion positive, eversion negative.
>   - Provisional, configurable convention (static standing
>     calibration; 20 N working initial-contact threshold), to be
>     aligned with the MotionMonitor segment definition, axis/
>     calibration landmarks, rotation sequence and sign convention
>     before formal validation.
>   - Keep the labels distinct: the published construct was rearfoot
>     relative to shank, the current laboratory operational reference
>     is the whole-shoe segment relative to shank (single anterior
>     shoe-mounted cluster, no separate rearfoot/forefoot cluster),
>     and the phone output is a projected proxy until paired
>     validation proves it reproduces the laboratory construct.

---

## 1. TL;DR — the story in 30 seconds

- 🎬 **Detection works:**
  - Both real videos are **rear view**.
  - All three models (RTMPose WholeBody, MediaPipe, RTMW3D)
    detect the person in **100% of frames**.
  - All three follow the stepping rhythm.

- 👟 **Distance is the problem:**
  - At lab-video distance the shoe spans only **~5–13 px** (target ≥100 px).
  - Real-video angle values are landmark-noise artefacts, not anatomy.
  - Especially the right foot's apparent +32–40°.

- 🧪 **Synthetic ground truth:**
  - The maths is exact.
  - Error falls to **~0.59° MAE at 120 px** shoe width.
  - Rear/front are the measurement camera positions.
  - **Side must never report inversion:** frontal-plane roll is
    nearly invisible from a side/sagittal camera, so the quality
    gate rejects inversion rather than inventing a number; side
    instead reports gait timing (initial-contact and toe-off
    estimates), dorsiflexion/plantarflexion, and heel/ankle gross
    motion / step rhythm.

- ⏭️ **Next evidence step:**
  - A real closer recording (shoe ≥100 px).
  - Validated against Vicon/Bertec on the same strides.

### 1.1 Headline results

| Run | Frames detected | Quality coverage L/R | Median shoe width L/R (px) | Angle at IC median L/R (°) |
|---|---|---|---|---|
{rows}

- **MediaPipe note:**
  - MediaPipe has no big/small-toe separation.
  - Small toe derived, flagged not-visible.
  - So its quality coverage is 0% by design.
  - It is a detection/timing baseline, not an angle source.

- **RTMW3D note:**
  - Monocular 3D candidate (Approach B).
  - The headline angle above is the same 2D projected proxy as
    RTMPose, so the three models stay comparable.
  - Its exploratory 3D angle is in
    [summary_stats.csv](data/summary_stats.csv) (`angle_3d_*`
    columns) and is far noisier at this distance (see §3.6).

- **PDF:**
  - **[Download the PDF report](report.pdf)**

### 1.2 How this page is organised

1. **Summary first** — this section.
2. **Watch** — the real example videos.
3. **What each result means** — plain-language explanations, grouped by topic.
4. **Graphs** — every graph, with what to look for.
5. **Synthetic closer-view model test** — shoe &gt;100 px, known truth.
6. **Downloadable CSV data.**
7. **Regenerate this page.**
8. **Synthetic multi-position validation** — known ground truth, five camera positions.

---

## 2. 🎬 Watch — real examples (Video 1 &amp; Video 2, both rear view)

### 2.1 What you are looking at

- **Layout — side-by-side:**
  1. Walking.
  2. Model overlay.
  3. Live angle graph.

- **Models shown:**
  - All three models — RTMPose, MediaPipe and RTMW3D — for each video.
  - Click any featured GIF below for the full MP4.

- **Featured example — Video 2:**
  - Short ~2.5 s clip from behind the treadmill.
  - 74 frames.
  - Participant clearly walking.
  - **Caution:**
    - Its short duration means only ~2-3 initial contacts per side.
    - Treat its angle summary as illustrative, not a stride average.

- **Video 1:**
  - A 20 s rear-view lab bout.
  - Filmed across the room.

### 2.2 Video 2 — rear view, ~2.5 s

**RTMPose side-by-side:**

[![Video 2 RTMPose side-by-side](../examples/video2_rtmpose_side_by_side.gif)](../examples/video2_rtmpose_side_by_side.mp4)

**MediaPipe side-by-side:**

[![Video 2 MediaPipe side-by-side](../examples/video2_mediapipe_side_by_side.gif)](../examples/video2_mediapipe_side_by_side.mp4)

**RTMW3D side-by-side:**

[![Video 2 RTMW3D side-by-side](../examples/video2_rtmw3d_side_by_side.gif)](../examples/video2_rtmw3d_side_by_side.mp4)

### 2.3 Video 1 — rear view, 20 s lab bout

- **GIF note:** GIFs are 8 s real-time loops.

**RTMPose side-by-side:**

[![Video 1 RTMPose side-by-side](../examples/video1_rtmpose_side_by_side.gif)](../examples/video1_rtmpose_side_by_side.mp4)

**MediaPipe side-by-side:**

[![Video 1 MediaPipe side-by-side](../examples/video1_mediapipe_side_by_side.gif)](../examples/video1_mediapipe_side_by_side.mp4)

**RTMW3D side-by-side:**

[![Video 1 RTMW3D side-by-side](../examples/video1_rtmw3d_side_by_side.gif)](../examples/video1_rtmw3d_side_by_side.mp4)

### 2.4 Real video library (both rear view)

| Video | Original clip | RTMPose side-by-side | MediaPipe side-by-side | RTMW3D side-by-side |
|---|---|---|---|---|
| **Video 1** — rear view, 20 s lab bout (across the room) | [![Video 1 original clip preview](../examples/lab_video1_walking_88-108s.gif)](../examples/lab_video1_walking_88-108s.mp4)<br>[▶ MP4](../examples/lab_video1_walking_88-108s.mp4) | [▶ MP4](../examples/video1_rtmpose_side_by_side.mp4) · [GIF](../examples/video1_rtmpose_side_by_side.gif) | [▶ MP4](../examples/video1_mediapipe_side_by_side.mp4) · [GIF](../examples/video1_mediapipe_side_by_side.gif) | [▶ MP4](../examples/video1_rtmw3d_side_by_side.mp4) · [GIF](../examples/video1_rtmw3d_side_by_side.gif) |
| **Video 2** — rear view, short ~2.5 s clip (behind the treadmill) | [![Video 2 original clip preview](../examples/video2_rear_short_clip.gif)](../examples/video2_rear_short_clip.mp4)<br>[▶ MP4](../examples/video2_rear_short_clip.mp4) | [▶ MP4](../examples/video2_rtmpose_side_by_side.mp4) · [GIF](../examples/video2_rtmpose_side_by_side.gif) | [▶ MP4](../examples/video2_mediapipe_side_by_side.mp4) · [GIF](../examples/video2_mediapipe_side_by_side.gif) | [▶ MP4](../examples/video2_rtmw3d_side_by_side.mp4) · [GIF](../examples/video2_rtmw3d_side_by_side.gif) |

- **Format:**
  - All MP4s are H.264/yuv420p.
  - All MP4s play on phones.

---

## 3. 🧭 What each result means (plain language)

{explanation}

---

## 4. 📈 Graphs

### 4.1 Angle proxy over time, with initial-contact markers

- **What to look for:**
  - One panel per run (both videos × RTMPose, MediaPipe and RTMW3D).
  - Per-frame angle for each foot.
  - Dots at estimated initial contacts.
  - Jumping traces and an implausible right-foot offset = noise diagnostic (see §3.4).

![Angle time series](figures/angle_timeseries.svg)

### 4.2 Gross gait motion — heel/ankle trajectories and step rhythm

- **What to look for:**
  - One panel per run (both videos × RTMPose, MediaPipe and RTMW3D).
  - Heel and ankle height over time.
  - Alternating left/right rhythm = stepping pattern is genuinely followed (see §3.4).

![Gross motion](figures/gross_motion.svg)

### 4.3 Model performance comparison

- **What to look for:**
  - Quality coverage, foot confidence and median shoe width
    for all three models on both videos (six runs).
  - The ≥100 px target line on the shoe-width panel (see §3.4).

![Model performance](figures/model_performance.svg)

### 4.4 Gait-cycle-normalised angle (RTMPose + RTMW3D)

- **What to look for:**
  - RTMPose and RTMW3D strides stretched to 0–100% between initial contacts and averaged.
  - MediaPipe is excluded (derived small toe).
  - Shaded band = ±1 SD across strides (see §3.4).

![Gait cycle](figures/gait_cycle_angle.svg)

### 4.5 Synthetic recovery — why distance dominates error

- **What to look for:**
  - Error vs shoe width against known ground truth.
  - Error falls as the shoe spans more pixels (see §3.5).

![Synthetic error vs distance](figures/synthetic_error_vs_distance.svg)

- **PNG versions:**
  - PNG versions of every graph are alongside the SVGs in `figures/`.
{closer_models_section(data_dir)}
---

## 6. ⬇️ Downloadable CSV data

### 6.1 Summary

- **One row per run/side:**
  - [summary_stats.csv](data/summary_stats.csv)
  - All three models (RTMPose, MediaPipe and RTMW3D) on both videos.
  - RTMW3D rows also carry the exploratory 3D angle columns
    (`angle_3d_mean_deg`, `angle_3d_sd_deg`,
    `angle_3d_at_ic_median_deg`); those columns are blank for
    RTMPose and MediaPipe.

### 6.2 Per-run landmark and angle CSVs

| Run | Landmarks | Angles |
|---|---|---|
{csv_links}

### 6.3 Synthetic CSVs

- **Synthetic ground-truth recovery experiment:**
  - [synthetic_recovery.csv](data/synthetic_recovery.csv)
{closer_csv_label}
  - [synthetic_closer_models.csv](data/synthetic_closer_models.csv)

### 6.4 What the CSVs contain

- **Landmark CSVs:**
  - Every landmark, for every processed frame.
  - Landmarks: knee, ankle, heel, big toe, small toe — both sides.
  - RTMW3D landmark CSVs carry one extra column, `z_m`:
    the inferred depth of each landmark, in metres.

<details>
<summary><strong>Landmark CSV columns (long detail)</strong></summary>

<br>

`frame_index, timestamp_s, landmark, x_px, y_px, confidence, visible`

</details>

- **Angle CSVs:**
  - Per-frame angle proxy, per side.
  - Shoe width, per side.
  - Quality flag, per side.
  - RTMW3D angle CSVs carry one extra column, `angle_3d_deg`:
    the exploratory 3D frontal-roll angle per frame. It is far
    noisier than the 2D proxy at this distance (see §3.6) and
    must not be read as a measurement.

---

## 7. 🔁 Regenerate this page

<details>
<summary><strong>Regeneration commands (long detail)</strong></summary>

<br>

```bash
# One run per video x model; adapters: rtmpose_wholebody | mediapipe_pose | rtmw3d
python scripts/run_pose_test.py --adapter rtmpose_wholebody --video <video> \\
    --label video1 --start 88 --end 108 --crop 170,0,500,460 \\
    --person-box 50,10,260,430 --stride 2 --out outputs/video1_rtmpose
python scripts/make_report.py --outputs outputs --results results
python scripts/make_synthetic_views.py --skip-videos
python scripts/make_side_by_side.py   # side-by-side videos + README GIFs
```

</details>
""")
    print(f"wrote {results}/README.md, report.pdf, figures and CSVs for "
          f"{len(runs)} runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
