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

RUNS = ["video1_rtmpose", "video1_mediapipe", "video2_rtmpose", "video2_mediapipe"]
LABELS = {"video1_rtmpose": "Video 1 · RTMPose WholeBody",
          "video1_mediapipe": "Video 1 · MediaPipe",
          "video2_rtmpose": "Video 2 · RTMPose WholeBody",
          "video2_mediapipe": "Video 2 · MediaPipe"}
SIDE_COLOUR = {"left": "#1f77b4", "right": "#2ca02c"}


def read_csv(path: Path) -> list[dict]:
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def initial_contacts(times: list[float], heel_y: list[float],
                     min_stride_s: float = 0.80) -> list[int]:
    """Kinematic IC proxy: smoothed heel-height (max y) local maxima."""
    smooth = [statistics.mean(heel_y[max(0, i - 2):i + 3])
              for i in range(len(heel_y))]
    events, last_t = [], -1e9
    for i in range(1, len(smooth) - 1):
        if smooth[i] > smooth[i - 1] and smooth[i] >= smooth[i + 1] \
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
        ax.set_title(run.label, loc="left", fontsize=11)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=7, ncol=2, loc="upper right")
    axes[-1].set_xlabel("time in segment (s)")
    fig.suptitle("Frontal-plane shoe-vs-shank angle proxy over time\n"
                 "(research only — at this distance values are noise-dominated, "
                 "especially right foot)", fontsize=12)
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
        ax.set_title(run.label, loc="left", fontsize=11)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=7, ncol=2, loc="lower right")
    axes[-1].set_xlabel("time in segment (s)")
    fig.suptitle("Gross gait motion — heel/ankle vertical trajectories\n"
                 "(dots = kinematic initial-contact proxy; alternating "
                 "left/right rhythm = steps)", fontsize=12)
    save(fig, figures, "gross_motion")


def graph_performance(plt, runs, figures):
    labels = [r.label.replace(" · ", "\n") for r in runs]
    x = range(len(runs))
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax, key, title, unit in (
            (axes[0], "quality_coverage", "Quality-gate coverage", "fraction"),
            (axes[1], "mean_foot_confidence", "Mean foot-landmark confidence", ""),
            (axes[2], "median_foot_width_px", "Median shoe width", "px")):
        for j, side in enumerate(("left", "right")):
            vals = [r.stats["sides"][side][key] for r in runs]
            ax.bar([i + (j - 0.5) * 0.38 for i in x], vals, width=0.38,
                   color=SIDE_COLOUR[side], label=side)
        ax.set_xticks(list(x), labels, fontsize=7)
        ax.set_title(title, fontsize=10)
        ax.set_ylabel(unit)
        ax.grid(axis="y", alpha=0.25)
        ax.legend(fontsize=8)
    axes[2].axhline(100, color="crimson", ls="--", lw=1.2)
    axes[2].text(0, 103, "closer-phone target ≳100 px", color="crimson",
                 fontsize=8)
    fig.suptitle("Model performance comparison (detection is not accuracy — "
                 "no Vicon ground truth yet)", fontsize=12)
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
        ax.set_title(f"{side} foot — RTMPose only", fontsize=11)
        ax.grid(alpha=0.25)
        ax.legend(fontsize=8)
    axes[0].set_ylabel("angle proxy (°), mean ± SD")
    fig.suptitle("Gait-cycle-normalised angle proxy (kinematic IC proxy; "
                 "noise-dominated at this range)", fontsize=12)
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
    ax.text(6, ax.get_ylim()[1] * 0.85, "lab videos\n(5–12 px)", fontsize=8)
    ax.axvline(100, color="crimson", ls="--", lw=1.2)
    ax.text(102, ax.get_ylim()[1] * 0.85, "closer phone\n≳100 px", fontsize=8,
            color="crimson")
    ax.set_xlabel("shoe width in image (px) — closer camera →")
    ax.set_ylabel("angle recovery error, MAE (°)")
    ax.set_title("Synthetic recovery: why camera distance dominates error\n"
                 "(known ground truth; does not validate models vs anatomy)")
    ax.grid(alpha=0.25)
    ax.legend()
    save(fig, figures, "synthetic_error_vs_distance")
    return data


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
    with open(data_dir / "summary_stats.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["run", "model", "side", "frames_detected",
                    "quality_coverage", "median_shoe_width_px",
                    "mean_foot_confidence", "angle_mean_deg", "angle_sd_deg",
                    "initial_contacts_kinematic", "angle_at_ic_median_deg",
                    "angle_at_ic_iqr_deg"])
        for run in runs:
            for side in ("left", "right"):
                s = run.stats["sides"][side]
                w.writerow([run.name, run.stats["adapter"], side,
                            run.stats["frames_detected"], s["quality_coverage"],
                            s["median_foot_width_px"], s["mean_foot_confidence"],
                            s["angle_deg_mean"], s["angle_deg_sd"],
                            s["kinematic_initial_contacts"],
                            s["angle_at_ic_median_deg"],
                            s["angle_at_ic_iqr_deg"]])
    if synthetic:
        with open(data_dir / "synthetic_recovery.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(synthetic[0].keys()))
            w.writeheader()
            w.writerows(synthetic)

    rows = "\n".join(
        f"| {r.label} | {r.stats['frames_detected']} | "
        f"{r.stats['sides']['left']['quality_coverage']:.0%} / "
        f"{r.stats['sides']['right']['quality_coverage']:.0%} | "
        f"{r.stats['sides']['left']['median_foot_width_px']} / "
        f"{r.stats['sides']['right']['median_foot_width_px']} | "
        f"{r.stats['sides']['left']['angle_at_ic_median_deg']} / "
        f"{r.stats['sides']['right']['angle_at_ic_median_deg']} |"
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

Regenerate everything on this page after each run:

```bash
python scripts/run_pose_test.py --adapter rtmpose_wholebody --video <video> \\
    --label video1 --start 88 --end 108 --crop 170,0,500,460 \\
    --person-box 50,10,260,430 --stride 2 --out outputs/video1_rtmpose
python scripts/make_report.py --outputs outputs --results results
python scripts/make_side_by_side.py   # side-by-side videos + README GIFs
```

## Side-by-side: walking | model overlay | live angle graph

Animated GIFs (also in `examples/` for the homepage):

![Video 1 RTMPose side-by-side](../examples/video1_rtmpose_side_by_side.gif)

![Video 2 RTMPose side-by-side](../examples/video2_rtmpose_side_by_side.gif)

Full H.264 side-by-side clips and per-model overlay clips are in
`examples/` (`*_side_by_side.mp4`, `*_overlay_h264.mp4`) alongside the
20 s public lab sample clips. Note: earlier overlay clips used the old
MPEG-4 Part 2 (`mp4v`) codec, which iPhones show as a static poster
frame — all clips are now H.264/yuv420p and play everywhere.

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
    print(f"wrote {results}/README.md, figures and CSVs for "
          f"{len(runs)} runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
