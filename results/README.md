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
| Video 2 (2.5 s rear) · RTMPose | 74 | 100% / 100% | 12.7 / 6.3 | 10.93 / 31.83 |
| Video 2 (2.5 s rear) · MediaPipe | 74 | 0% / 0% | 2.6 / 2.2 | 29.93 / 71.51 |
| Video 1 (20 s rear) · RTMPose WholeBody | 300 | 100% / 100% | 12.3 / 7.2 | 9.4 / 39.81 |
| Video 1 (20 s rear) · MediaPipe | 300 | 0% / 0% | 2.3 / 3.0 | -17.14 / 63.68 |

MediaPipe has no big/small-toe separation (small toe derived, flagged
not-visible), so its quality coverage is 0% by design — it is a
detection/timing baseline, not an angle source.


## What each result means (plain language)

First, the names. **Video 1** and **Video 2** are the two real lab
videos — **both are rear view** (participant walking away from the
camera, facing the screen). Video 1 is the longer 20-second bout
filmed across the room; Video 2 is the short ~2.5-second clip from
behind the treadmill. Each video was run through two pose models:
**RTMPose WholeBody** (the measurement candidate — it detects heel,
big toe and small toe separately) and **MediaPipe Pose** (the
baseline — it does not separate big toe from small toe). So every
"Video 1 · RTMPose", "Video 2 · MediaPipe" etc. label is simply
*which video* × *which model*. The numbers below describe the
current runs in [summary_stats.csv](data/summary_stats.csv).

### The summary-table metrics, one by one

- **Frames detected** — how many processed frames the model found
  the person in. Video 1: 300/300 sampled frames (every 2nd frame
  of the 20 s segment). Video 2: 74/74 frames. Both models score
  **100% detection**. Plain meaning: *finding and following the
  person works.* Detection is not accuracy — a model can track
  someone in every frame and still measure the foot angle badly.
- **Quality coverage (L/R)** — the fraction of frames, per foot,
  that pass the quality gate (every needed landmark visible with
  confidence ≥ 0.50). RTMPose passes **100% / 100%** in both
  videos. MediaPipe passes **0% / 0%**, on purpose: it has no
  separate big-toe/small-toe landmarks, so the toe line that
  defines shoe roll cannot be formed and the gate correctly
  refuses to report an angle. Plain meaning: *RTMPose is allowed
  to report; MediaPipe is a detection/timing baseline only.*
  Note the gate checks visibility/confidence, not distance — so
  100% coverage does **not** mean the angle is accurate (see shoe
  width next).
- **Median shoe width (px)** — the typical horizontal distance
  between the big-toe and small-toe landmarks, in image pixels.
  This is the single most important number on the page. RTMPose
  measures only **12.3 / 7.2 px** (Video 1, left/right) and
  **12.7 / 6.3 px** (Video 2); MediaPipe's derived toe points are
  2–3 px apart, which is meaningless. Our target for a closer
  phone view is **≥100 px**. Plain meaning: *at lab-video
  distance the shoe is a handful of pixels wide, so a 1-pixel
  landmark wobble swings the angle by many degrees. The camera
  is simply too far away for angle measurement.*
- **Mean foot confidence (0–1)** — the model's own certainty score
  for the heel/big-toe/small-toe landmarks, averaged. RTMPose:
  0.73–0.79. MediaPipe: 0.83. Plain meaning: *both models think
  they can see the feet — but confidence is the model's opinion,
  not proof.* MediaPipe is the most "confident" yet cannot report
  an angle at all, which shows why confidence alone must never be
  read as accuracy.
- **Angle mean / angle SD (°)** — the average and spread (standard
  deviation) of the per-frame angle proxy across the whole clip,
  all gait phases included. RTMPose SD is **13–18°**; MediaPipe
  SD is **24–44°**. Plain meaning: *the frame-to-frame angle jumps
  around a lot — far more than real ankle motion between frames —
  which is the fingerprint of landmark noise at this distance.*
  The mean itself is not a clinical quantity (it mixes stance and
  swing), so do not read it as "the person's inversion".
- **Initial contacts (kinematic)** — how many foot-strike moments
  were estimated from heel-height minima (a video-only proxy, not
  the Bertec force plate). Video 1: 17 per side with RTMPose
  (17–18 MediaPipe). Video 2: only 2–3 per side because the clip
  is 2.5 s. Plain meaning: *step timing can be picked out of the
  video, but it has not yet been checked against force data.*
- **Angle at IC median / IQR (°)** — the middle value (median) of
  the angle proxy at those estimated initial-contact moments, and
  the IQR (spread of the middle half of strides; blank for
  Video 2 because fewer than 4 contacts make an IQR meaningless).
  RTMPose Video 1: **+9.4° left / +39.8° right**, IQR 6.7° / 15.7°.
  Video 2: **+10.9° / +31.8°**. Plain meaning: *do not believe
  these as anatomy.* A +40° inversion at foot strike is not
  physically plausible walking; it is an artefact (next point).
  MediaPipe's IC values (e.g. +71.5°) are shown in the CSV for
  completeness but are gate-rejected and must be ignored.

### Why the right-foot angles look extreme

The right shoe is narrower in the image than the left (6–7 px vs
12–13 px — it is farther from / more occluded to the camera). The
angle comes from the tilt of the big-toe→small-toe line: over a
7 px line, the big toe sitting just ~4 px higher than the small
toe already reads as roughly +30–40° of "inversion". So the
right foot's +32–40° is mostly a few pixels of landmark placement
error, magnified by distance. The left foot (+9–11°) is less
extreme only because its line is about twice as wide. Neither is
a validated measurement yet.

### What each graph shows

- **Angle proxy over time** — the per-frame angle for each foot,
  with dots at estimated initial contacts. Read it as a noise
  diagnostic: a trustworthy signal would be smooth and repeatable
  stride to stride; these traces jump, and the right foot sits at
  an implausible offset. It proves the pipeline produces a
  continuous angle stream, not that the values are right.
- **Gross gait motion** — heel and ankle height over time. The
  alternating left/right rhythm and regular dots show the models
  genuinely follow the stepping pattern. Plain meaning: *gross
  tracking and step timing work even at this distance; it is the
  fine foot-roll angle that distance destroys.*
- **Model performance comparison** — the three bar panels are
  quality coverage, foot confidence and median shoe width per
  video × model, with the ≥100 px target line on the shoe-width
  panel. It summarises the story above: detection/coverage look
  perfect, confidence looks fine, shoe width is ~10× too small.
- **Gait-cycle-normalised angle** — RTMPose strides stretched to
  0–100% between initial contacts and averaged (Video 1: 16 left /
  12 right cycles; Video 2: only 1–2 cycles, so its line is
  illustrative). The shaded band is ±1 SD across strides. A wide
  band and a right-foot curve offset far from the left confirm
  stride-to-stride noise, not a stable gait pattern.
- **Synthetic recovery vs distance** — see below.

### Synthetic results (known ground truth)

Synthetic data is computer-generated walking where the true
inversion is known exactly (−4° to +12°), so error can be measured
directly. Two experiments:

1. **Recovery vs shoe width.** With zero landmark noise the maths
   recovers the angle exactly (MAE 0.0°) — the geometry code is
   correct. With 1 px of landmark noise, mean absolute error
   (MAE, the typical size of the mistake) is **4.10° at 16 px**
   shoe width (lab-video-like), **2.19° at 30 px**, **1.12° at
   60 px** and **0.59° at 120 px** (closer phone). Doubling the
   noise roughly doubles the error. Plain meaning: *distance is
   the dominant error term; moving the phone closer is worth more
   than any software tweak.* This validates the maths, not the
   pose models against real anatomy.
2. **Camera-position validation** (1,200 synthetic strides per
   view, 1.5 px noise). **Bias** is the systematic offset (does it
   read consistently high/low?); **MAE** is the typical absolute
   error; **coverage** is the fraction of strides the quality
   gate accepts. Rear: bias +0.24°, MAE **2.11°**, 100% coverage,
   58.3 px shoe. Front: bias −0.12°, MAE **1.68°**, 100%, 92.5 px.
   Rear-oblique: bias +1.12°, MAE **5.50°**, improving to
   **3.89°** with azimuth (viewing-angle) correction. Front-oblique:
   bias +2.56°, MAE **13.06°**, still **9.45°** corrected — poor.
   Side: **0% coverage** — roll is nearly invisible from the side,
   so the gate rejects every stride and reports nothing, which is
   the correct behaviour. Plain meaning: *rear and front are the
   measurement positions; rear-oblique is usable with correction;
   front-oblique needs care; side is for timing/dorsiflexion only
   — never inversion.* The synthetic motion graphs show the same
   thing visually: recovered angle tracks the dashed ground truth
   from rear/front, drifts from oblique views, and is
   gate-rejected from the side; gross-motion panels confirm heel/
   ankle rhythm is visible from every view even when roll is not.

### What is and is not validated

**Shown so far:** end-to-end plumbing (record → detect → overlay →
live graph → auto-saved video/GIF/CSVs); 100% detection on both
real videos; gross step tracking/timing; correct angle maths on
synthetic ground truth; how error scales with distance and camera
position; a quality gate that refuses MediaPipe and side-view
angles instead of inventing numbers.

**Not yet validated:** angle accuracy against Vicon/Bertec/
MotionMonitor on the same strides (no paired ground truth yet —
so no accuracy, bias or limits-of-agreement claims for real
people); initial-contact timing against force data; repeatability
and baseline-vs-cued change detection; any camera position other
than rear with real footage; marker-free/clinic clothing; clinical
use of any kind. All real-video angles remain **research only**.

### Practical conclusions

1. Keep RTMPose WholeBody as the measurement model; keep
   MediaPipe as detection/timing baseline.
2. Move the phone much closer (shoe ≥100 px) — this is the
   highest-value next step; synthetic error falls from ~4° to
   ~0.6° MAE.
3. Film from the rear (front also works synthetically); treat
   oblique views with correction and caution; never report
   inversion from the side.
4. Collect longer bouts than Video 2's 2.5 s so stride averages
   and IQRs are meaningful.
5. Next evidence milestone is paired lab validation against
   Vicon/Bertec on the same strides before any accuracy or
   clinical claim.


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
