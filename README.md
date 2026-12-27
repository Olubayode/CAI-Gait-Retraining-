# 🦶 CAI Gait Retraining

### Markerless smartphone gait assessment for chronic ankle instability

**One phone. No reflective markers. Frontal-plane ankle angle at initial
contact — measured, graphed, and compared baseline vs. cued.**

[📊 Results & graphs](results/README.md) ·
[⬇️ Downloadable CSVs](results/data/summary_stats.csv) ·
[🏗️ Architecture](docs/ARCHITECTURE.md) ·
[✅ Validation plan](docs/VALIDATION_PLAN.md) ·
[🗺️ Roadmap](docs/ROADMAP.md)

> ⚠️ **Research only.** This software is an offline research prototype. Its
> outputs are not clinical measurements and must not be used for diagnosis,
> treatment decisions, or unsupervised training until validated against a
> laboratory reference standard (Vicon / Bertec / MotionMonitor) on the same
> strides and released through an appropriate clinical governance process.

## 🎬 See it move — real lab footage, two models

Every panel is a live three-way view: **🔵 original walking** |
**🟣 model overlay** (landmarks + shank/shoe segments) | **live
frontal-plane angle graph** with a moving cursor. Blue = original,
purple = model.

|  | **RTMPose WholeBody** | **MediaPipe Pose** |
|---|---|---|
| **Video 1**<br>rear view · 20 s lab bout | ![Video 1 RTMPose side by side](examples/video1_rtmpose_side_by_side.gif) | ![Video 1 MediaPipe side by side](examples/video1_mediapipe_side_by_side.gif) |
| **Video 2**<br>rear view · ~2.5 s clip | ![Video 2 RTMPose side by side](examples/video2_rtmpose_side_by_side.gif) | ![Video 2 MediaPipe side by side](examples/video2_mediapipe_side_by_side.gif) |

*Both videos are **rear-view** footage: Video 1 is a 20 s lab bout
filmed across the room; Video 2 is a short ~2.5 s clip from behind the
treadmill. Full graphs, motion plots, per-frame CSVs and the PDF
report: **[results page →](results/README.md)***

> 📷 **Camera-position takeaway (synthetic multi-position testing):**
> **Rear and front are the measurement positions; rear-oblique is usable
> with correction; front-oblique needs care; side is for
> timing/dorsiflexion only — never inversion.**
> Rear MAE 2.11°, front 1.68°, rear-oblique 5.50° → 3.89° corrected,
> front-oblique 13.06° → 9.45° corrected, side 0% coverage (quality
> gate correctly rejects every stride). Per-view motion graphs and
> synthetic side-by-side videos: [results page](results/README.md).

## 🎥 Video library

### Real lab videos (both rear view)

| Video | Original clip | RTMPose side-by-side | MediaPipe side-by-side |
|---|---|---|---|
| **Video 1** — rear view, 20 s lab bout (across the room) | [![Video 1 original clip preview](examples/lab_video1_walking_88-108s.gif)](examples/lab_video1_walking_88-108s.mp4)<br>[▶ MP4](examples/lab_video1_walking_88-108s.mp4) | [▶ MP4](examples/video1_rtmpose_side_by_side.mp4) · [GIF](examples/video1_rtmpose_side_by_side.gif) | [▶ MP4](examples/video1_mediapipe_side_by_side.mp4) · [GIF](examples/video1_mediapipe_side_by_side.gif) |
| **Video 2** — rear view, short ~2.5 s clip (behind the treadmill) | [![Video 2 original clip preview](examples/video2_rear_short_clip.gif)](examples/video2_rear_short_clip.mp4)<br>[▶ MP4](examples/video2_rear_short_clip.mp4) | [▶ MP4](examples/video2_rtmpose_side_by_side.mp4) · [GIF](examples/video2_rtmpose_side_by_side.gif) | [▶ MP4](examples/video2_mediapipe_side_by_side.mp4) · [GIF](examples/video2_mediapipe_side_by_side.gif) |

### Synthetic camera-position videos (known ground truth)

| Camera position | Preview (GIF — click for MP4) | Synthetic result |
|---|---|---|
| **Rear** | [![Rear synthetic preview](examples/synthetic_rear_side_by_side.gif)](examples/synthetic_rear_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_rear_side_by_side.mp4) | MAE 2.11° — measurement position |
| **Front** | [![Front synthetic preview](examples/synthetic_front_side_by_side.gif)](examples/synthetic_front_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_front_side_by_side.mp4) | MAE 1.68° — measurement position |
| **Rear-oblique (right)** | [![Rear-oblique (right) synthetic preview](examples/synthetic_rear-oblique-right_side_by_side.gif)](examples/synthetic_rear-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_rear-oblique-right_side_by_side.mp4) | MAE 5.50° → 3.89° corrected — usable with correction |
| **Front-oblique (right)** | [![Front-oblique (right) synthetic preview](examples/synthetic_front-oblique-right_side_by_side.gif)](examples/synthetic_front-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_front-oblique-right_side_by_side.mp4) | MAE 13.06° → 9.45° corrected — needs care |
| **Side (right)** | [![Side (right) synthetic preview](examples/synthetic_side-right_side_by_side.gif)](examples/synthetic_side-right_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_side-right_side_by_side.mp4) | 0% coverage, gate-rejected — timing/dorsiflexion only, never inversion |

Each synthetic side-by-side shows original synthetic walking | landmark/segment overlay | live graph of recovered angle vs known ground truth. Plain synthetic view clips are also available for [front](examples/synthetic_front_view.mp4) and [side](examples/synthetic_side-right_view.mp4). *GIF previews above play inline; click any preview for the full MP4. (Previews display once the GIF files are uploaded to the repo.)*

## 📈 Key results snapshot

| Finding | Result |
|---|---|
| Detection | Both models track the participant in **100%** of sampled frames (Video 1: 300/300, Video 2: 74/74) |
| RTMPose quality coverage | **100%** both sides, both videos |
| MediaPipe angle coverage | **0%** by design — no big/small-toe separation, so the quality gate correctly refuses an angle |
| Limiting factor | Shoe spans only ~5–13 px at lab distance → angle is noise-dominated; closer phone view required (target ≥100 px shoe width) |
| Synthetic recovery | 1 px landmark noise ≈ 4.1° MAE at 16 px shoe width, but only **0.59° at 120 px** |
| Tests | 54 automated tests passing (geometry sign/mirroring, events, MDC, quality, views) |

Honest status: the plumbing works end-to-end — detection, overlay,
live graph, auto-saved video/GIF/CSVs — but **angle accuracy against
Vicon is not yet validated**, and distance is the dominant error term.
That is exactly what the paired lab validation stage is for.

### What these results mean (brief)

**Video 1** (20 s) and **Video 2** (~2.5 s) are both rear-view lab
videos; each was run through RTMPose and MediaPipe. In plain terms:
both models **find and follow the person in 100% of frames** and the
step rhythm/timing is clearly tracked, but the shoe is only
~6–13 px wide at this distance (target ≥100 px), so the foot-roll
angle is noise-dominated — the right foot's apparent +32–40° is a
few pixels of landmark error, not anatomy. RTMPose passes the
quality gate 100% because it separates big/small toe; MediaPipe
scores 0% by design because it cannot, so it is a detection/timing
baseline only. Synthetic tests with known ground truth show the
maths is exact and error falls from ~4.1° MAE at lab distance to
0.59° with a closer phone, and that rear/front are the measurement
positions (side view correctly reports no inversion angle). Full
metric-by-metric explanation:
[What each result means](results/README.md#what-each-result-means-plain-language).

## What it measures

The target quantity is the **frontal-plane angle of the whole shoe relative
to the shank at initial contact** during treadmill walking, compared between
a baseline bout and a cued bout for the same individual. Change is judged
against the individual's own baseline and a measurement-noise (MDC) band —
there is no universal inversion cutoff.

The core research challenge is estimating shoe and shank orientation
accurately enough **without reflective markers**. The AI estimates body/foot
landmarks (knee, ankle, heel, big toe, small toe), not the laboratory
markers; depending on markers would fail in ordinary clinic use.

## Approaches under evaluation

| Approach | Capture | Model | Role |
|---|---|---|---|
| A | 1 camera | RTMPose WholeBody (2D) | Comparator |
| B | 1 camera | Monocular 3D pose (RTMW3D candidate — verify availability/licence/foot landmarks) | Main development candidate |
| C | 2 cameras | Calibrated multi-view triangulation | Parallel candidate / fallback |
| Baseline | 1 camera | MediaPipe Pose | Baseline / mobile candidate |
| Reference | 11-camera Vicon + Bertec treadmill + MotionMonitor | Marker-based | Validation ground truth |

Objective: find the **minimum hardware configuration** that produces
clinically trustworthy measurements, not force one camera at all costs.

## Architecture

![System architecture flowchart](docs/figures/architecture_flowchart.svg)

<details>
<summary>Same flowchart as Mermaid source (for editing)</summary>

```mermaid
flowchart TD
    A1["A: 1 camera, 2D pose<br/>RTMPose WholeBody"] --> U
    A2["B: 1 camera, monocular 3D<br/>RTMW3D candidate"] --> U
    A3["C: 2 cameras, calibrated<br/>triangulation"] --> U
    U["Unified landmark / segment data<br/>+ quality control"] --> B["Biomechanical engine<br/>gait events, joint angles,<br/>spatiotemporal metrics"]
    B --> P["Personalized assessment<br/>individual baseline, MDC band,<br/>uncertainty, indeterminate verdicts"]
    P --> R["Clinical retraining<br/>individualized targets,<br/>clinician-supervised feedback"]
    REF["Laboratory reference<br/>Vicon + Bertec + MotionMonitor"] -.->|validation on same strides| B
```

</details>

Regenerate the diagram images with `python scripts/make_diagrams.py`.

## Camera positions — front, back, oblique or side

The design is **not posterior-only**. Supported phone positions are
rear (posterior), rear-oblique, front, front-oblique, and side
(sagittal), on either side of the treadmill:

![Supported camera positions](docs/figures/camera_positions.svg)

Why posterior is still the **primary view for lab validation**: the
participant faces a projection screen, so a phone behind the treadmill
sees the frontal plane of the shank/shoe — the plane inversion lives
in — without capturing the face, and without the screen occluding the
legs. Rear-oblique is the pilot comparison and may reduce
self-occlusion of the far foot.

The other positions remain available by design, with honest trade-offs:

| Position | Strength | Limitation |
|---|---|---|
| Rear / posterior | Frontal plane, no face, matches lab layout | Far foot can be occluded |
| Rear-oblique | Frontal plane + depth cues, less occlusion | Projected angle needs view-specific calibration |
| Front / front-oblique | Frontal plane | Face/privacy; projection screen occludes in the lab |
| Side (sagittal) | Gait timing, dorsiflexion/plantarflexion | Weak for inversion roll — roll is nearly invisible from the side |

**No view is assumed equally accurate.** "Supported by design" means
the pipeline *accepts and records* that phone position — it does not
mean the angles from that position are already validated. Posterior
(rear) is the primary view for lab validation; each other position
requires its own validation against the laboratory reference before
its angles are trusted.

**You select the position when you run the model.** Pass
`--view rear|rear-oblique-left|rear-oblique-right|front|front-oblique-left|front-oblique-right|side-left|side-right`,
or omit it in an interactive terminal and the runner asks you to pick
from a numbered menu (Enter = rear). The chosen view, its guidance and
any warnings (e.g. side view is weak for inversion roll; front view
captures the face) are printed and recorded in `stats.json` and
`manifest.json` for every run.

### One camera or several? Leg assignment made simple

- **Single camera (default):** you select only the camera *position*
  (`--view rear`, `front`, …). That one camera tracks **both legs**.
  You are **never** asked which camera is for the right leg and which
  is for the left leg — there is only one camera, so the question
  does not exist.
- **Multiple cameras (`--cameras 2`):** now leg assignment matters,
  so you choose which camera focuses on the **right leg** and which
  focuses on the **left leg**, and each camera's position is
  selectable independently:

  ```bash
  # Right-leg camera rear-oblique-right, left-leg camera rear-oblique-left
  python scripts/run_pose_test.py --cameras 2 \
      --right-camera-view rear-oblique-right \
      --left-camera-view rear-oblique-left \
      --camera-id camera-right ...   # this video came from the right-leg camera
  # or explicit assignments:
  python scripts/run_pose_test.py \
      --camera camR=rear-oblique-right:right \
      --camera camL=rear-oblique-left:left --camera-id camR ...
  ```

  Defaults are rear-oblique on each leg's own side (less occlusion of
  the far foot); in an interactive terminal you are prompted per leg.
  The full setup — camera count, each camera's position and focus
  leg, and which camera recorded the video — is recorded in
  `stats.json` and `manifest.json` (`camera_setup` / `this_camera`).
  Implementation: `src/cai_gait/cameras.py`.

**Synthetic validation per position (known ground truth).** Synthetic
walking videos with known inversion (-4..+12°) were rendered from rear,
front, rear-oblique, front-oblique and side positions, and the
production pipeline run per view (1.5 px landmark noise, at initial
contact): rear MAE 2.11°, front 1.68°, rear-oblique 5.50° (3.89° with
azimuth correction), front-oblique 13.06° (9.45° corrected), side 0%
usable strides (shoe-width gate rejects — roll is nearly invisible
sagittally). Full table, graph, CSV and per-view sample videos:
[results/README.md](results/README.md). This is synthetic validation of
geometry/view sensitivity only, **not** anatomical or pose-model
validation; it is the baseline to replace view by view as real
per-position data is validated against the laboratory reference.
Regenerate with `python scripts/make_synthetic_views.py`.

**Practical takeaway for the lab (based on the synthetic
multi-position testing above): rear and front are the measurement
positions; rear-oblique is usable with correction; front-oblique
needs care; side is for timing/dorsiflexion only — never inversion.**
Rear MAE 2.11° and front 1.68° at initial contact; rear-oblique
5.50° improving to 3.89° with azimuth correction; front-oblique
13.06° (9.45° corrected) — perspective error stays large; side 0%
coverage because the shoe-width/quality gate rejects every stride
(roll is nearly invisible sagittally), so no inversion angle is
reported from a side position. Motion graphs per view (angle vs
known ground truth and heel/ankle gross motion) are on the
[results page](results/README.md).

## Laboratory reference setup

Validation sessions use an 11-camera Vicon motion-capture system around a
split-belt Bertec instrumented treadmill, with MotionMonitor software and
tripod high-speed cameras. Participants wear a standardized lab shoe with a
pressure insole (a separate data stream) and reflective marker clusters:
lateral shank, back of thigh, center-back pelvis/sacrum, and a **single
anterior shoe-mounted cluster** close to the ankle — the shoe is tracked as
one rigid segment, with no separate rearfoot/forefoot clusters. The
participant faces a projection screen, so a phone behind the treadmill sees
the posterior view (frontal plane of shank/shoe, no face). Posterior is the
primary phone view for lab validation; front, oblique and side positions
are also supported by design (see Camera positions above), each requiring
view-specific validation.

Lab photos and setup descriptions may be shared publicly; **participant
MotionMonitor data/exports are never committed to this repository** (see
`.gitignore` — research data and video formats are excluded).

## Provisional measurement convention

Implemented as configuration (`configs/default_convention.json`), not
hard-coded, so it can be aligned with the laboratory configuration:

| Parameter | Provisional value |
|---|---|
| Inversion | Positive (+) |
| Eversion | Negative (−) |
| Angle | Whole shoe relative to shank |
| Calibration | Static standing reference |
| Rotation sequence | Standard 3D sequence (configurable) |
| Initial contact | 20 N vertical-force threshold (configurable) |
| Unit | Degrees |

## Quickstart

Requires Python ≥ 3.10. The core package is standard-library only.

```bash
pip install -e .
cai-gait demo --output-dir demo_output   # synthetic baseline-vs-cue demo
cai-gait convention                      # print active convention
python -m unittest discover -s tests -v  # run tests
```

The demo uses **synthetic data only** and writes `report.json`,
`strides.csv`, and `manifest.json`. It demonstrates the geometry, force-event,
quality and MDC-comparison pipeline; it is not a validation result.

## Live display + automatic saving

Add `--display` to watch the model work in real time — a live window
shows **original walking | model overlay | live angle graph** updating
as frames are processed (press `q` to stop the display; the run
continues). If no display is available (headless), it warns and
continues saving outputs.

After every run the runner **automatically saves** `side_by_side.mp4`,
`side_by_side.gif` and `overlay_h264.mp4` in the output folder
(smooth, full source frame rate with interpolated landmarks), plus
`landmarks.csv`, `angles.csv`, `stats.json` and `manifest.json`.
Use `--no-save-media` to skip the videos. Then regenerate the
graphs/CSVs/PDF/results page with `make_report.py` (see below).

```bash
python scripts/run_pose_test.py --adapter rtmpose_wholebody \
    --video lab.mp4 --label video1 --start 88 --end 108 \
    --crop 250,0,620,460 --view rear --display \
    --out outputs/video1_rtmpose
python scripts/make_report.py --outputs outputs --results results
```

## Results & downloads

- **[📊 Results page](results/README.md)** — motion graphs, synthetic
  per-position validation, summary table, side-by-side visuals
- **[⬇️ Summary CSV](results/data/summary_stats.csv)** ·
  [Video 1 landmarks](results/data/video1_rtmpose_landmarks.csv) ·
  [Video 1 angles](results/data/video1_rtmpose_angles.csv) ·
  [Video 2 landmarks](results/data/video2_rtmpose_landmarks.csv) ·
  [Video 2 angles](results/data/video2_rtmpose_angles.csv) ·
  [Synthetic views](results/data/synthetic_views.csv)
- **[🏗️ Architecture](docs/ARCHITECTURE.md)** ·
  [✅ Validation plan](docs/VALIDATION_PLAN.md) ·
  [🗺️ Roadmap](docs/ROADMAP.md)**

## Repository layout

```
configs/    measurement-convention configuration
docs/       architecture, validation plan, roadmap, figures/ (diagram images)
src/cai_gait/
  convention.py   configurable sign/calibration/sequence/threshold
  landmarks.py    shared landmark schema for all adapters
  geometry.py     2D projected angle + 3D relative rotation
  events.py       force-threshold and kinematic gait events
  quality.py      quality gating, coverage
  comparison.py   baseline vs cue with MDC band
  adapters.py     real RTMPose WholeBody (A) + MediaPipe baseline adapters;
                  RTMW3D (B) / triangulation (C) stubs
  synthetic.py    synthetic closer-range data with known inversion
  ingest.py       video metadata + timestamp preservation contract
  manifest.py     reproducible run manifests
  cli.py          command-line interface + synthetic demo
scripts/    run_pose_test.py (adapter -> CSV/stats/overlays), make_synthetic.py,
            make_report.py (graphs + CSVs + PDF + results page, computed
            from run data), make_side_by_side.py, make_diagrams.py
            (architecture flowchart + camera-position images)
results/    pose-test graphs (SVG/PNG), downloadable CSVs, PDF report, index
examples/   public lab sample clips, side-by-side GIFs/clips, H.264 overlays
tests/      unit tests (geometry sign/mirroring, events, MDC, quality, manifest)
```

## Pose models (optional extras)

Approach A (RTMPose/RTMW WholeBody via rtmlib + ONNX Runtime) and the
MediaPipe Pose Landmarker baseline are wired in as real adapters; the core
package remains standard-library only.

```bash
pip install -e ".[pose]"       # RTMPose WholeBody
pip install -e ".[mediapipe]"  # MediaPipe baseline (+ model bundle, see adapters.py)
python scripts/run_pose_test.py --adapter rtmpose_wholebody \
    --video examples/lab_video1_walking_88-108s.mp4 --label video1 \
    --crop 170,0,500,460 --person-box 50,10,260,430 --out outputs/video1
python scripts/make_synthetic.py --out outputs/synthetic
python scripts/make_report.py --outputs outputs --results results  # graphs+CSVs+report
python scripts/make_side_by_side.py  # side-by-side videos + README GIFs (H.264)
```

First test on across-the-room lab footage (2026-12-27): both models track
the participant in 100% of sampled frames after cropping, but the shoe
spans only ~5-12 px, so the frontal-plane angle proxy is dominated by
landmark noise (SD 8-18° for RTMPose; MediaPipe has no big/small-toe
separation at all). A closer phone view is required — synthetic recovery
tests show 1 px landmark noise costs ~4° MAE at 16 px shoe width but only
~0.6° at 120 px. See `docs/ARCHITECTURE.md`.

## Status

Offline prototype with real pose adapters. Validation against the
laboratory reference has not yet been performed. Proposed error gates in `docs/VALIDATION_PLAN.md` are prospective
engineering targets, not published clinical standards, and any illustrative
numbers are labelled hypothetical.

## License

Apache-2.0 (see `LICENSE`).
