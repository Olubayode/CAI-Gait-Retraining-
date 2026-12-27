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

## Featured real example — new short rear-view clip (~2.5 s)

Side-by-side: walking | model overlay | live angle graph. This short
rear-view clip (74 frames, participant clearly walking) is the featured
real-data example; its short duration means only ~2-3 initial contacts
per side, so treat its angle summary as illustrative, not a stride
average. Animated GIF (file in `examples/`):

![New short clip RTMPose side-by-side](../examples/newvideo_rtmpose_side_by_side.gif)

![New short clip MediaPipe side-by-side](../examples/newvideo_mediapipe_side_by_side.gif)

Secondary example — Video 1 (20 s):

![Video 1 RTMPose side-by-side](../examples/video1_rtmpose_side_by_side.gif)

Video 2's 308-328 s segment is kept in the data tables below for
completeness but is **not featured**: frame-difference checks confirm
the composite moves (no frozen frames), yet the participant is mostly
standing/slow in that segment, so it looks static. Its clips remain in
`examples/` as secondary material.

Full H.264 side-by-side clips and per-model overlay clips are in
`examples/` (`*_side_by_side.mp4`, `*_overlay_h264.mp4`) alongside the
20 s public lab sample clips. Note: earlier overlay clips used the old
MPEG-4 Part 2 (`mp4v`) codec, which iPhones show as a static poster
frame — all clips are now H.264/yuv420p and play everywhere.

## Summary

| Run | Frames detected | Quality coverage L/R | Median shoe width L/R (px) | Angle at IC median L/R (°) |
|---|---|---|---|---|
| New short clip (~2.5 s, rear) · RTMPose | 74 | 100% / 100% | 12.7 / 6.3 | 10.93 / 31.83 |
| New short clip (~2.5 s, rear) · MediaPipe | 74 | 0% / 0% | 2.6 / 2.2 | 29.93 / 71.51 |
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
- [newvideo_rtmpose_landmarks.csv](data/newvideo_rtmpose_landmarks.csv) · [newvideo_rtmpose_angles.csv](data/newvideo_rtmpose_angles.csv)
- [newvideo_mediapipe_landmarks.csv](data/newvideo_mediapipe_landmarks.csv) · [newvideo_mediapipe_angles.csv](data/newvideo_mediapipe_angles.csv)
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

<!-- synthetic-views:start -->
## Synthetic multi-position validation (known ground truth)

Synthetic walking videos were rendered from five phone positions with
known inversion (-4..+12° at initial contact); synthetic 3D landmarks
were projected into each view, landmark noise (1.5 px) added, and the
production geometry/quality pipeline run per view. Sample videos/GIFs
per view are in `examples/` (`synthetic_<view>_view.mp4/.gif`), plus
side-by-side composites (`synthetic_<view>_side_by_side.mp4/.gif`):
original synthetic walking | landmark/segment overlay | live angle
graph of recovered angle vs known ground truth with a moving cursor
(side view shows gate-rejected throughout).

![Synthetic view validation](figures/synthetic_views.svg)

| Camera view | Azimuth from rear | Coverage | Median shoe width (px) | Bias (°) | MAE (°) | MAE with azimuth correction (°) |
|---|---|---|---|---|---|---|
| rear | 0° | 100.0% | 58.3 | 0.24 | 2.11 | 2.11 |
| rear-oblique-right | 45° | 100.0% | 49.7 | 1.12 | 5.5 | 3.89 |
| side-right | 90° | 0.0% | 16.4 | — | — | — |
| front-oblique-right | 135° | 100.0% | 48.9 | 2.56 | 13.06 | 9.45 |
| front | 180° | 100.0% | 92.5 | -0.12 | 1.68 | 1.68 |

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
