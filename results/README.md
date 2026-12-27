# Pose-test results — graphs, videos and downloadable data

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
python scripts/run_pose_test.py --adapter rtmpose_wholebody --video <video> \
    --label video1 --start 88 --end 108 --crop 170,0,500,460 \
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
| Video 1 · RTMPose WholeBody | 300 | 100% / 100% | 12.3 / 7.2 | 9.4 / 39.81 |
| Video 1 · MediaPipe | 300 | 0% / 0% | 2.3 / 3.0 | -17.14 / 63.68 |
| Video 2 · RTMPose WholeBody | 300 | 97% / 100% | 10.7 / 4.9 | -3.25 / 47.06 |
| Video 2 · MediaPipe | 300 | 0% / 0% | 3.5 / 3.0 | 23.23 / 61.53 |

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
- [video1_rtmpose_landmarks.csv](data/video1_rtmpose_landmarks.csv) · [video1_rtmpose_angles.csv](data/video1_rtmpose_angles.csv)
- [video1_mediapipe_landmarks.csv](data/video1_mediapipe_landmarks.csv) · [video1_mediapipe_angles.csv](data/video1_mediapipe_angles.csv)
- [video2_rtmpose_landmarks.csv](data/video2_rtmpose_landmarks.csv) · [video2_rtmpose_angles.csv](data/video2_rtmpose_angles.csv)
- [video2_mediapipe_landmarks.csv](data/video2_mediapipe_landmarks.csv) · [video2_mediapipe_angles.csv](data/video2_mediapipe_angles.csv)
- [synthetic_recovery.csv](data/synthetic_recovery.csv) — synthetic
  ground-truth recovery experiment

Landmark CSVs contain every landmark (knee, ankle, heel, big toe, small
toe, both sides) for every processed frame: `frame_index, timestamp_s,
landmark, x_px, y_px, confidence, visible`. Angle CSVs contain the
per-frame angle proxy, shoe width and quality flag per side.
