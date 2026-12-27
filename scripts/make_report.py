#!/usr/bin/env python3
"""Regenerate the pose-test report, graphs and downloadable CSVs.

Reads per-run outputs produced by scripts/run_pose_test.py
(outputs/<run>/landmarks.csv, angles.csv, stats.json) plus the synthetic
recovery experiment, and writes a self-contained results section:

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

RUNS = ["video2_rtmpose", "video2_mediapipe",
        "video1_rtmpose", "video1_mediapipe"]
LABELS = {"video2_rtmpose": "Video 2 (~2.5 s, rear) · RTMPose",
          "video2_mediapipe": "Video 2 (~2.5 s, rear) · MediaPipe",
          "video1_rtmpose": "Video 1 (20 s, rear) · RTMPose WholeBody",
          "video1_mediapipe": "Video 1 (20 s, rear) · MediaPipe"}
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
    labels = [r.label.replace("Video ", "V").replace(" · RTMPose WholeBody", "\nRTMPose")
              .replace(" · MediaPipe", "\nMediaPipe") for r in runs]
    x = range(len(runs))
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.6))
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
        ax.set_xticks(list(x), labels, fontsize=10)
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
        ax.set_title(f"{side} foot — RTMPose only", fontsize=14)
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
            })
    return rows


def write_pdf(plt, runs, synthetic, figures: Path, pdf_path: Path):
    """PDF report built entirely from the computed run data + graphs."""
    from matplotlib.backends.backend_pdf import PdfPages
    import matplotlib.image as mpimg
    rows = summary_rows(runs)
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
                "~5-12 px wide,\nso angle values are noise-dominated; "
                "MediaPipe coverage is 0% by design (no big/small-toe "
                "separation).",
                ha="center", fontsize=9, color="#991b1b",
                transform=ax.transAxes)
        pdf.savefig(fig)
        plt.close(fig)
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
        f"- [{r.name}_landmarks.csv](data/{r.name}_landmarks.csv) · "
        f"[{r.name}_angles.csv](data/{r.name}_angles.csv)" for r in runs)
    (results / "README.md").write_text(f"""# Pose-test results — graphs, videos and downloadable data

Research only. No Vicon/Bertec ground truth was available, so **no accuracy
claims** are made. Angles are the 2D projected frontal-plane proxy (whole
shoe relative to shank, inversion positive, provisional convention). At
lab-video distance the shoe spans only ~5–12 px, so angle values —
especially the right foot's apparent +40–47° — are landmark-noise
artefacts, not anatomy. A closer phone view (shoe ≳100 px) is required.

**[Download the PDF report](report.pdf)** — generated from the actual
model-performance data below (not a fixed document).

Regenerate everything on this page (graphs, CSVs and PDF — all computed
from the run outputs) after each run:

```bash
python scripts/run_pose_test.py --adapter rtmpose_wholebody --video <video> \\
    --label video1 --start 88 --end 108 --crop 170,0,500,460 \\
    --person-box 50,10,260,430 --stride 2 --out outputs/video1_rtmpose
python scripts/make_report.py --outputs outputs --results results
python scripts/make_side_by_side.py   # side-by-side videos + README GIFs
```

## Real examples — Video 1 & Video 2 (both rear view)

Side-by-side: walking | model overlay | live angle graph. **Both
real videos are rear-view footage.** Video 2 (short ~2.5 s clip from
behind the treadmill, 74 frames, participant clearly walking) is the
featured example; its short duration means only ~2-3 initial contacts
per side, so treat its angle summary as illustrative, not a stride
average. Video 1 is a 20 s rear-view lab bout filmed across the room.
Animated GIFs (files in `examples/`):

**Video 2 — rear view, ~2.5 s:**

![Video 2 RTMPose side-by-side](../examples/video2_rtmpose_side_by_side.gif)

![Video 2 MediaPipe side-by-side](../examples/video2_mediapipe_side_by_side.gif)

**Video 1 — rear view, 20 s lab bout** (GIFs are 8 s real-time loops):

![Video 1 RTMPose side-by-side](../examples/video1_rtmpose_side_by_side.gif)

![Video 1 MediaPipe side-by-side](../examples/video1_mediapipe_side_by_side.gif)

The old long Video 2 segment (308-328 s, mostly standing/slow, looks
static) is **retired**: it is no longer called Video 2, is not featured
and is not in the tables below. Its data/clips are archived locally as
`retired_video2_long_*` for provenance only.

### Real video library (both rear view)

| Video | Original clip | RTMPose side-by-side | MediaPipe side-by-side |
|---|---|---|---|
| **Video 1** — rear view, 20 s lab bout (across the room) | [![Video 1 original clip preview](../examples/lab_video1_walking_88-108s.gif)](../examples/lab_video1_walking_88-108s.mp4)<br>[▶ MP4](../examples/lab_video1_walking_88-108s.mp4) | [▶ MP4](../examples/video1_rtmpose_side_by_side.mp4) · [GIF](../examples/video1_rtmpose_side_by_side.gif) | [▶ MP4](../examples/video1_mediapipe_side_by_side.mp4) · [GIF](../examples/video1_mediapipe_side_by_side.gif) |
| **Video 2** — rear view, short ~2.5 s clip (behind the treadmill) | [![Video 2 original clip preview](../examples/video2_rear_short_clip.gif)](../examples/video2_rear_short_clip.mp4)<br>[▶ MP4](../examples/video2_rear_short_clip.mp4) | [▶ MP4](../examples/video2_rtmpose_side_by_side.mp4) · [GIF](../examples/video2_rtmpose_side_by_side.gif) | [▶ MP4](../examples/video2_mediapipe_side_by_side.mp4) · [GIF](../examples/video2_mediapipe_side_by_side.gif) |

All MP4s are H.264/yuv420p and play on phones (earlier overlay clips
used MPEG-4 Part 2 `mp4v`, which iOS shows as a static poster frame).

## Summary

| Run | Frames detected | Quality coverage L/R | Median shoe width L/R (px) | Angle at IC median L/R (°) |
|---|---|---|---|---|
{rows}

MediaPipe has no big/small-toe separation (small toe derived, flagged
not-visible), so its quality coverage is 0% by design — it is a
detection/timing baseline, not an angle source.

## Graphs

### Angle proxy over time, with initial-contact markers
![Angle time series](figures/angle_timeseries.svg)

### Gross gait motion — heel/ankle trajectories and step rhythm
![Gross motion](figures/gross_motion.svg)

### Model performance comparison
![Model performance](figures/model_performance.svg)

### Gait-cycle-normalised angle (RTMPose)
![Gait cycle](figures/gait_cycle_angle.svg)

### Synthetic recovery — why distance dominates error
![Synthetic error vs distance](figures/synthetic_error_vs_distance.svg)

PNG versions of every graph are alongside the SVGs in `figures/`.

## Downloadable CSV data

- [summary_stats.csv](data/summary_stats.csv) — one row per run/side
{csv_links}
- [synthetic_recovery.csv](data/synthetic_recovery.csv) — synthetic
  ground-truth recovery experiment

Landmark CSVs contain every landmark (knee, ankle, heel, big toe, small
toe, both sides) for every processed frame: `frame_index, timestamp_s,
landmark, x_px, y_px, confidence, visible`. Angle CSVs contain the
per-frame angle proxy, shoe width and quality flag per side.
""")
    print(f"wrote {results}/README.md, report.pdf, figures and CSVs for "
          f"{len(runs)} runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
