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
| Video 2 (~2.5 s, rear) · RTMPose | 74 | 100% / 100% | 12.7 / 6.3 | 10.93 / 31.83 |
| Video 2 (~2.5 s, rear) · MediaPipe | 74 | 0% / 0% | 2.6 / 2.2 | 29.93 / 71.51 |
| Video 1 (20 s, rear) · RTMPose WholeBody | 300 | 100% / 100% | 12.3 / 7.2 | 9.4 / 39.81 |
| Video 1 (20 s, rear) · MediaPipe | 300 | 0% / 0% | 2.3 / 3.0 | -17.14 / 63.68 |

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
- [video2_rtmpose_landmarks.csv](data/video2_rtmpose_landmarks.csv) · [video2_rtmpose_angles.csv](data/video2_rtmpose_angles.csv)
- [video2_mediapipe_landmarks.csv](data/video2_mediapipe_landmarks.csv) · [video2_mediapipe_angles.csv](data/video2_mediapipe_angles.csv)
- [video1_rtmpose_landmarks.csv](data/video1_rtmpose_landmarks.csv) · [video1_rtmpose_angles.csv](data/video1_rtmpose_angles.csv)
- [video1_mediapipe_landmarks.csv](data/video1_mediapipe_landmarks.csv) · [video1_mediapipe_angles.csv](data/video1_mediapipe_angles.csv)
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
production geometry/quality pipeline run per view.

### Synthetic video library

| Camera position | Preview (GIF — click for MP4) | Synthetic result |
|---|---|---|
| **Rear** | [![Rear synthetic preview](../examples/synthetic_rear_side_by_side.gif)](../examples/synthetic_rear_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_rear_side_by_side.mp4) | MAE 2.11° — measurement position |
| **Front** | [![Front synthetic preview](../examples/synthetic_front_side_by_side.gif)](../examples/synthetic_front_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_front_side_by_side.mp4) | MAE 1.68° — measurement position |
| **Rear-oblique (right)** | [![Rear-oblique (right) synthetic preview](../examples/synthetic_rear-oblique-right_side_by_side.gif)](../examples/synthetic_rear-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_rear-oblique-right_side_by_side.mp4) | MAE 5.50° → 3.89° corrected — usable with correction |
| **Front-oblique (right)** | [![Front-oblique (right) synthetic preview](../examples/synthetic_front-oblique-right_side_by_side.gif)](../examples/synthetic_front-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_front-oblique-right_side_by_side.mp4) | MAE 13.06° → 9.45° corrected — needs care |
| **Side (right)** | [![Side (right) synthetic preview](../examples/synthetic_side-right_side_by_side.gif)](../examples/synthetic_side-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_side-right_side_by_side.mp4) | 0% coverage, gate-rejected — timing/dorsiflexion only, never inversion |

Each synthetic side-by-side shows original synthetic walking | landmark/segment overlay | live graph of recovered angle vs known ground truth. Plain synthetic view clips are also available for [front](../examples/synthetic_front_view.mp4) and [side](../examples/synthetic_side-right_view.mp4). *GIF previews above play inline; click any preview for the full MP4. (Previews display once the GIF files are uploaded to the repo.)* The side view shows gate-rejected
throughout.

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
