# 🦶 CAI Gait Retraining

### Markerless smartphone gait assessment for chronic ankle instability

**One phone. No reflective markers.**

- **What is measured:** frontal-plane ankle angle at initial contact
- **How it is shown:** measured, graphed, and compared baseline vs. cued

[📊 Results & graphs](results/README.md) ·
[⬇️ Downloadable CSVs](results/data/summary_stats.csv) ·
[🧭 Research strategy](docs/RESEARCH_STRATEGY.md) ·
[🏗️ Architecture](docs/ARCHITECTURE.md) ·
[✅ Validation plan](docs/VALIDATION_PLAN.md) ·
[🗺️ Roadmap](docs/ROADMAP.md) ·
[🧾 Build log 26–27 Dec 2026](docs/BUILD_LOG_2026-12-27.md)

> ⚠️ **Research only.**
>
> - **What this is:** an offline research prototype
> - **What this is not:** a clinical measurement tool
> - **Do not use it for:** diagnosis, treatment decisions, or unsupervised training
> - **Until:** validated against a laboratory reference standard
>   (Vicon / Bertec / MotionMonitor) on the same strides, and released
>   through an appropriate clinical governance process

---

## 🎬 See it move — real lab footage, three models

**Summary first:** all three models find and follow the person in the
real rear-view lab videos below. The angle itself is not yet validated —
see Key results below.

### How to read every panel

Every panel is a live three-way view:

1. **🔵 Original walking** — blue label
2. **🟣 Model overlay** — purple label
   - Landmarks
   - Shank / shoe segments
3. **Live frontal-plane angle graph**
   - With a moving cursor

*GIF previews play inline below; click any preview for the full MP4.
The panels are stacked and labelled so they stay readable on a phone.*

#### Video 1 — rear view · 20 s lab bout

**RTMPose WholeBody**

[![Video 1 RTMPose side by side](examples/video1_rtmpose_side_by_side.gif)](examples/video1_rtmpose_side_by_side.mp4)

[▶ Watch Video 1 RTMPose WholeBody side-by-side MP4](examples/video1_rtmpose_side_by_side.mp4)

**RTMW3D (monocular 3D)**

[![Video 1 RTMW3D side by side](examples/video1_rtmw3d_side_by_side.gif)](examples/video1_rtmw3d_side_by_side.mp4)

[▶ Watch Video 1 RTMW3D side-by-side MP4](examples/video1_rtmw3d_side_by_side.mp4)

**MediaPipe Pose**

[![Video 1 MediaPipe side by side](examples/video1_mediapipe_side_by_side.gif)](examples/video1_mediapipe_side_by_side.mp4)

[▶ Watch Video 1 MediaPipe Pose side-by-side MP4](examples/video1_mediapipe_side_by_side.mp4)

#### Video 2 — rear view · ~2.5 s clip

**RTMPose WholeBody**

[![Video 2 RTMPose side by side](examples/video2_rtmpose_side_by_side.gif)](examples/video2_rtmpose_side_by_side.mp4)

[▶ Watch Video 2 RTMPose WholeBody side-by-side MP4](examples/video2_rtmpose_side_by_side.mp4)

**RTMW3D (monocular 3D)**

[![Video 2 RTMW3D side by side](examples/video2_rtmw3d_side_by_side.gif)](examples/video2_rtmw3d_side_by_side.mp4)

[▶ Watch Video 2 RTMW3D side-by-side MP4](examples/video2_rtmw3d_side_by_side.mp4)

**MediaPipe Pose**

[![Video 2 MediaPipe side by side](examples/video2_mediapipe_side_by_side.gif)](examples/video2_mediapipe_side_by_side.mp4)

[▶ Watch Video 2 MediaPipe Pose side-by-side MP4](examples/video2_mediapipe_side_by_side.mp4)

### The two videos, in brief

- **Both videos are rear-view footage**
  - **Video 1:** a 20 s lab bout filmed across the room
  - **Video 2:** a short ~2.5 s clip from behind the treadmill
- **More detail:** full graphs, motion plots, per-frame CSVs and the
  PDF report — **[results page →](results/README.md)**

### 📷 Camera-position takeaway

> **Rear and front are the measurement positions; rear-oblique is
> usable with correction; front-oblique needs care; side must never
> report inversion and instead reports timing,
> dorsiflexion/plantarflexion and gross motion.**

- **Source:** synthetic multi-position testing
- **Rear:** MAE 2.11°
- **Front:** MAE 1.68°
- **Rear-oblique:** MAE 5.50° → 3.89° corrected
- **Front-oblique:** MAE 13.06° → 9.45° corrected
- **Side:** 0% inversion coverage
  - **Side must never report inversion:** frontal-plane shoe roll is
    nearly invisible from a sagittal (side) camera, so the quality
    gate correctly rejects inversion on every stride rather than
    inventing a number.
  - **What side reports instead:** gait timing (initial-contact and
    toe-off estimates), dorsiflexion/plantarflexion, and heel/ankle
    gross motion / step rhythm — each still requiring its own
    validation before it is trusted.
- **More detail:** per-view motion graphs and synthetic side-by-side
  videos — [results page](results/README.md)

---

## 🎥 Video library

### Real lab videos (both rear view)

#### Video 1 — rear view, 20 s lab bout (across the room)

- **Original clip:** [![Video 1 original clip preview](examples/lab_video1_walking_88-108s.gif)](examples/lab_video1_walking_88-108s.mp4)<br>[▶ MP4](examples/lab_video1_walking_88-108s.mp4)
- **RTMPose side-by-side:** [▶ MP4](examples/video1_rtmpose_side_by_side.mp4) · [GIF](examples/video1_rtmpose_side_by_side.gif)
- **RTMW3D side-by-side:** [▶ MP4](examples/video1_rtmw3d_side_by_side.mp4) · [GIF](examples/video1_rtmw3d_side_by_side.gif)
- **MediaPipe side-by-side:** [▶ MP4](examples/video1_mediapipe_side_by_side.mp4) · [GIF](examples/video1_mediapipe_side_by_side.gif)

#### Video 2 — rear view, short ~2.5 s clip (behind the treadmill)

- **Original clip:** [![Video 2 original clip preview](examples/video2_rear_short_clip.gif)](examples/video2_rear_short_clip.mp4)<br>[▶ MP4](examples/video2_rear_short_clip.mp4)
- **RTMPose side-by-side:** [▶ MP4](examples/video2_rtmpose_side_by_side.mp4) · [GIF](examples/video2_rtmpose_side_by_side.gif)
- **RTMW3D side-by-side:** [▶ MP4](examples/video2_rtmw3d_side_by_side.mp4) · [GIF](examples/video2_rtmw3d_side_by_side.gif)
- **MediaPipe side-by-side:** [▶ MP4](examples/video2_mediapipe_side_by_side.mp4) · [GIF](examples/video2_mediapipe_side_by_side.gif)

### Synthetic camera-position videos (known ground truth)

| Camera position | Preview (GIF — click for MP4) | Synthetic result |
|---|---|---|
| **Rear** | [![Rear synthetic preview](examples/synthetic_rear_side_by_side.gif)](examples/synthetic_rear_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_rear_side_by_side.mp4) | MAE 2.11° — measurement position |
| **Front** | [![Front synthetic preview](examples/synthetic_front_side_by_side.gif)](examples/synthetic_front_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_front_side_by_side.mp4) | MAE 1.68° — measurement position |
| **Rear-oblique (right)** | [![Rear-oblique (right) synthetic preview](examples/synthetic_rear-oblique-right_side_by_side.gif)](examples/synthetic_rear-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_rear-oblique-right_side_by_side.mp4) | MAE 5.50° → 3.89° corrected — usable with correction |
| **Front-oblique (right)** | [![Front-oblique (right) synthetic preview](examples/synthetic_front-oblique-right_side_by_side.gif)](examples/synthetic_front-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_front-oblique-right_side_by_side.mp4) | MAE 13.06° → 9.45° corrected — needs care |
| **Side (right)** | [![Side (right) synthetic preview](examples/synthetic_side-right_side_by_side.gif)](examples/synthetic_side-right_side_by_side.mp4)<br>[▶ Watch MP4](examples/synthetic_side-right_side_by_side.mp4) | 0% inversion coverage, gate-rejected — **never reports inversion**; reports timing, dorsiflexion/plantarflexion and gross motion instead |

### How to read the synthetic videos

- **Each synthetic side-by-side shows, left to right:**
  1. Original synthetic walking
  2. Landmark / segment overlay
  3. Live graph of recovered angle vs. known ground truth
- **Plain synthetic view clips are also available:**
  - [front](examples/synthetic_front_view.mp4)
  - [side](examples/synthetic_side-right_view.mp4)
- **Previews:** *GIF previews above play inline; click any preview
  for the full MP4. (Previews display once the GIF files are uploaded
  to the repo.)*

---

## 📈 Key results snapshot

| Finding | Result |
|---|---|
| Detection | All three models (RTMPose WholeBody, RTMW3D and MediaPipe Pose) track the participant in **100%** of sampled frames (Video 1: 300/300, Video 2: 74/74) |
| RTMPose quality coverage | **100%** both sides, both videos |
| RTMW3D quality coverage — Video 1 | **100% / 97%** (left / right); median shoe width 16.4 / 8.2 px (left / right); angle at initial contact +3.7° / +34.1° (left / right) |
| RTMW3D quality coverage — Video 2 | **100% / 97%** (left / right); median shoe width 15.2 / 7.6 px (left / right); angle at initial contact +0.2° / +30.3° (left / right) |
| RTMW3D 3D angle | Exploratory and **very noisy at lab distance (SD 23–41°)** — not yet usable or validated; a closer view and paired Vicon/Bertec validation are needed |
| MediaPipe angle coverage | **0%** by design — no big/small-toe separation, so the quality gate correctly refuses an angle |
| Limiting factor | Shoe spans only ~5–16 px at lab distance (RTMW3D median shoe width up to 16.4 px) → angle is noise-dominated; closer phone view required (target ≥100 px shoe width) |
| Synthetic recovery | 1 px landmark noise ≈ 4.1° MAE at 16 px shoe width, but only **0.59° at 120 px** |
| Synthetic closer-view model test (shoe ~102.5 px, known truth) | All three models run: RTMPose 100% detection, MAE 28.7°/36.8°; MediaPipe 0% detection on mannequin; RTMW3D 100% detection, coverage 0%/14.4%, 2D MAE 23.6°/43.5°, exploratory 3D MAE 80.4°/72.2° — mannequin realism limits, not real-person accuracy |
| Published comparator | **Foot4D vs. Vicon** (*Sensors*, July 2026; 60 ankle-injury patients, paired strides): ankle frontal-plane **ICC ≈ 0.807**, the lower edge of "good" — a dedicated markerless system is weakest at exactly this project's angle. **Comparator only, not our result**; it confirms the limiting factor and benchmarks our future paired validation |
| Our agreement statistics | **Pending validation** — ICC(2,1) + 95% CI, bias, MAE/RMSE, Bland–Altman limits, SEM, MDC95 and coverage are implemented and unit-tested in `cai_gait.agreement` and return a `pending_validation` state (no numbers, no errors) until paired Vicon/Bertec/MotionMonitor strides exist |
| Tests | 63 automated tests passing (geometry sign/mirroring, events, MDC, quality, views, agreement/ICC) |

### Honest status

- **What works:** the plumbing works end-to-end
  - Detection
  - Overlay
  - Live graph
  - Auto-saved video / GIF / CSVs
- **What is not yet done:** **angle accuracy against Vicon is not yet
  validated**
- **Dominant error term:** distance
- **Next step:** that is exactly what the paired lab validation stage
  is for

### What these results mean (brief)

**The setup**

- **Video 1:** 20 s, rear-view lab video
- **Video 2:** ~2.5 s, rear-view lab video
- **Each was run through:** RTMPose WholeBody, RTMW3D and MediaPipe Pose

**What worked**

- **Finding the person:** all three models **find and follow the
  person in 100% of frames**
- **Timing:** the step rhythm / timing is clearly tracked

**What limits the angle**

- **Shoe size on screen:** only ~6–16 px wide at this distance
  (RTMW3D median shoe width 16.4 / 8.2 px on Video 1 and
  15.2 / 7.6 px on Video 2, left / right)
  - **Target:** ≥100 px
- **Result:** the foot-roll angle is noise-dominated
  - **Example:** the right foot's apparent +30–40° is a few pixels of
    landmark error, not anatomy

**Why the three models score differently**

- **RTMPose — 100% quality-gate pass**
  - Because it separates big / small toe
- **RTMW3D — 100% / 97% quality-gate pass (left / right, both videos)**
  - Because it also separates big / small toe, and adds inferred
    depth (monocular 3D)
  - **Video 1:** angle at initial contact +3.7° / +34.1° (left / right)
  - **Video 2:** angle at initial contact +0.2° / +30.3° (left / right)
  - **But:** its exploratory 3D angle is very noisy at lab distance
    (SD 23–41°), so it is not yet usable or validated
- **MediaPipe — 0% by design**
  - Because it cannot separate big / small toe
  - So it is a detection / timing baseline only

**What the synthetic tests show**

- **The maths:** exact, in tests with known ground truth
- **Error vs. distance:** falls from ~4.1° MAE at lab distance to
  0.59° with a closer phone
- **Camera position:** rear / front are the measurement positions
  - **Side view must never report inversion**, because frontal-plane
    roll is nearly invisible from the side; the quality gate rejects
    inversion instead of inventing a number, while side view can
    report gait timing, dorsiflexion/plantarflexion, and heel/ankle
    gross motion / step rhythm (subject to separate validation).

**Full explanation:**
[What each result means](results/README.md#what-each-result-means-plain-language)

---

## What it measures

### The target quantity

- **Angle:** the **frontal-plane angle of the whole shoe relative to
  the shank**
- **Moment:** at initial contact
- **Activity:** during treadmill walking
- **Comparison:** between a baseline bout and a cued bout
  - For the same individual

### Keeping three labels distinct

- **Published construct:** the earlier published work described
  rearfoot inversion relative to the shank at initial contact.
- **Current laboratory operational construct:** because the current
  setup uses one single anterior shoe-mounted cluster and tracks the
  standardized shoe as one rigid segment, the laboratory reference is
  operationally the **whole-shoe segment relative to the shank**.
- **Phone estimate:** until paired validation and MotionMonitor
  alignment are complete, the phone output is a **projected
  frontal-plane proxy** for that construct, not automatically the
  same anatomical quantity.
- **Why this matters:** these labels must not be conflated, because
  calling every number “rearfoot inversion” before the segment
  definition, calibration landmarks, rotation sequence and sign
  convention are aligned could hide a real measurement difference.

### How change is judged

- **Against:** the individual's own baseline
- **And against:** a measurement-noise (MDC) band
- **Not against:** a universal inversion cutoff — there is none

### The core research challenge

- **Challenge:** estimating shoe and shank orientation accurately
  enough **without reflective markers**
- **What the AI estimates:** body / foot landmarks
  - Knee
  - Ankle
  - Heel
  - Big toe
  - Small toe
- **What the AI does not estimate:** the laboratory reflective
  markers themselves, because depending on markers (or on the white
  marker straps) would fail in ordinary clinic use, where patients
  will not be wearing them.
- **Why heel-toe points alone are not enough:** a heel-to-toe line
  does not by itself define shoe roll/inversion; from one camera the
  system must infer the shoe's three-dimensional orientation from
  visible shoe shape, shading and motion, and two shank points
  (knee and ankle) do not by themselves define complete 3D shank
  orientation.
- **Honest output rule:** when the evidence is insufficient, the
  system must output uncertainty/quality flags and an
  **indeterminate** result rather than a confident but wrong angle.
- **Research approach:** this is use-inspired measurement research,
  not an app in search of a claim. The project works on the current
  limiting factor — presently closer-shot measurement validity —
  through validity, reliability/change-detection, and feasibility
  evidence before clinical or live-feedback claims. See
  [Research strategy](docs/RESEARCH_STRATEGY.md).

---

## Approaches under evaluation

| Approach | Capture | Model | Role |
|---|---|---|---|
| A | 1 camera | RTMPose WholeBody (2D) | Comparator |
| B | 1 camera | RTMW3D monocular 3D (wired offline via rtmlib ONNX; run on Video 1 + Video 2) | Main development candidate |
| C | 2 cameras | Calibrated multi-view triangulation | Parallel candidate / fallback |
| Baseline | 1 camera | MediaPipe Pose | Baseline / mobile candidate |
| Reference | 11-camera Vicon + Bertec treadmill + MotionMonitor | Marker-based | Validation ground truth |

- **Current status of the three models:** RTMPose WholeBody (A),
  RTMW3D (B) and MediaPipe Pose (baseline) have all been wired in
  and run offline on Video 1 and Video 2; RTMW3D's exploratory 3D
  angle is very noisy at lab distance (SD 23–41°) and, like the
  others, is not yet validated against the laboratory reference.

### Objective

- **Goal:** find the **minimum hardware configuration** that produces
  clinically trustworthy measurements
- **Not the goal:** force one camera at all costs

---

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

- **Regenerate the diagram images:**
  `python scripts/make_diagrams.py`

---

## Camera positions — front, back, oblique or side

**Summary first:** the design is **not posterior-only**, but rear /
front are the measurement positions and no view is assumed equally
accurate.

### Supported positions

Supported phone positions, on either side of the treadmill:

- **Rear** (posterior)
- **Rear-oblique**
- **Front**
- **Front-oblique**
- **Side** (sagittal)

![Supported camera positions](docs/figures/camera_positions.svg)

### Why posterior is still the primary view for lab validation

1. **Lab layout:** the participant faces a projection screen
2. **Phone placement:** behind the treadmill
3. **What it sees:** the frontal plane of the shank / shoe
   - The plane inversion lives in
4. **Privacy:** without capturing the face
5. **Occlusion:** without the screen occluding the legs

- **Rear-oblique:** the pilot comparison
  - May reduce self-occlusion of the far foot

### Honest trade-offs by position

The other positions remain available by design:

| Position | Strength | Limitation |
|---|---|---|
| Rear / posterior | Frontal plane, no face, matches lab layout | Far foot can be occluded |
| Rear-oblique | Frontal plane + depth cues, less occlusion | Projected angle needs view-specific calibration |
| Front / front-oblique | Frontal plane | Face/privacy; projection screen occludes in the lab |
| Side (sagittal) | Gait timing (initial contact / toe-off), dorsiflexion/plantarflexion, heel/ankle gross motion and step rhythm | **Must never report inversion:** frontal-plane roll is nearly invisible from the side, so the quality gate rejects inversion rather than inventing a number |

### What "supported" does — and does not — mean

- **No view is assumed equally accurate**
- **"Supported by design" means:**
  - The pipeline *accepts and records* that phone position
- **It does not mean:**
  - The angles from that position are already validated
- **Primary view for lab validation:** posterior (rear)
- **Every other position:** requires its own validation against the
  laboratory reference before its angles are trusted

### You select the position when you run the model

**Two ways to choose:**

1. **Pass the flag:**
   `--view rear|rear-oblique-left|rear-oblique-right|front|front-oblique-left|front-oblique-right|side-left|side-right`
2. **Or omit it** in an interactive terminal
   - The runner asks you to pick from a numbered menu
   - Enter = rear

**What gets recorded, every run:**

- The chosen view
- Its guidance
- Any warnings, for example:
  - Side view must never report inversion, because frontal-plane
    roll is nearly invisible sagittally; it reports timing,
    dorsiflexion/plantarflexion and gross motion instead
  - Front view captures the face, so privacy must be considered
- **Where:** printed, and recorded in `stats.json` and `manifest.json`

### One camera or several? Leg assignment made simple

#### Single camera (default)

- **You select only:** the camera *position*
  - For example `--view rear`, `front`, …
- **That one camera tracks:** **both legs**
- **You are never asked:** which camera is for the right leg and which
  is for the left leg
  - There is only one camera, so the question does not exist

#### Multiple cameras (`--cameras 2`)

- **Now leg assignment matters**, so you choose:
  - Which camera focuses on the **right leg**
  - Which camera focuses on the **left leg**
- **Each camera's position:** selectable independently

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

- **Defaults:** rear-oblique on each leg's own side
  - Less occlusion of the far foot
- **Interactive terminal:** you are prompted per leg
- **Recorded in** `stats.json` and `manifest.json`
  (`camera_setup` / `this_camera`):
  - Camera count
  - Each camera's position
  - Each camera's focus leg
  - Which camera recorded the video
- **Implementation:** `src/cai_gait/cameras.py`

### Synthetic validation per position (known ground truth)

**Summary first:** rear and front recover the known angle best;
oblique views need correction; side reports no usable strides for inversion (it must never report inversion) and instead reports timing, dorsiflexion/plantarflexion and gross motion.

| Position | MAE at initial contact | Reading |
|---|---|---|
| Rear | 2.11° | Measurement position |
| Front | 1.68° | Measurement position |
| Rear-oblique | 5.50° (3.89° with azimuth correction) | Usable with correction |
| Front-oblique | 13.06° (9.45° corrected) | Needs care |
| Side | 0% usable strides **for inversion** | **Never reports inversion:** the shoe-width/quality gate rejects inversion because roll is nearly invisible sagittally; side instead reports timing, dorsiflexion/plantarflexion and gross motion |

<details>
<summary>How the synthetic validation was run, and what it does not prove</summary>

- **Videos:** synthetic walking videos with known inversion (-4..+12°)
- **Rendered from:** rear, front, rear-oblique, front-oblique and
  side positions
- **Pipeline:** the production pipeline, run per view
- **Landmark noise:** 1.5 px
- **Measured at:** initial contact
- **Results:**
  - Rear MAE 2.11°
  - Front MAE 1.68°
  - Rear-oblique MAE 5.50° (3.89° with azimuth correction)
  - Front-oblique MAE 13.06° (9.45° corrected)
  - Side 0% usable strides
    - Shoe-width gate rejects
    - Roll is nearly invisible sagittally
- **Full detail:** table, graph, CSV and per-view sample videos —
  [results/README.md](results/README.md)
- **What this is:** synthetic validation of geometry / view
  sensitivity only
- **What this is not:** anatomical or pose-model validation
- **Its role:** the baseline to replace view by view, as real
  per-position data is validated against the laboratory reference
- **Regenerate:** `python scripts/make_synthetic_views.py`

</details>

### Practical takeaway for the lab

**Based on the synthetic multi-position testing above:**

> **Rear and front are the measurement positions; rear-oblique is
> usable with correction; front-oblique needs care; side must never
> report inversion and instead reports timing,
> dorsiflexion/plantarflexion and gross motion.**

- **Rear:** MAE 2.11° at initial contact
- **Front:** MAE 1.68° at initial contact
- **Rear-oblique:** 5.50°, improving to 3.89° with azimuth correction
- **Front-oblique:** 13.06° (9.45° corrected)
  - Perspective error stays large
- **Side:** 0% coverage **for inversion**
  - **Side must never report inversion:** the shoe-width / quality
    gate rejects inversion on every stride because frontal-plane
    roll is nearly invisible sagittally, so no inversion angle is
    reported from a side position rather than inventing one.
  - **What side reports instead:** gait timing (initial-contact and
    toe-off estimates), dorsiflexion/plantarflexion, and heel/ankle
    gross motion / step rhythm, each subject to its own validation.
- **Motion graphs per view** — angle vs. known ground truth, and
  heel/ankle gross motion — are on the [results page](results/README.md)

---

## Laboratory reference setup

### Equipment

- **Motion capture:** 11-camera Vicon system
- **Treadmill:** split-belt Bertec instrumented treadmill
- **Software:** MotionMonitor
- **Cameras:** tripod high-speed cameras

### What the participant wears

- **Shoe:** a standardized lab shoe
- **Pressure insole:** a Moticon pressure insole inside the shoe,
  which is a separate tracker/data stream from the external Vicon
  marker clusters and must not be confused with them.
- **Reflective marker clusters:** every white strap carries a marker
  cluster; the clusters are:
  - Lateral shank
  - Back of thigh
  - Center-back pelvis / sacrum
  - **Single anterior shoe-mounted cluster**, close to the ankle
    - The shoe is tracked as one rigid segment
    - No separate rearfoot / forefoot clusters

### Appearance details that affect phone tracking

- **Low contrast:** a black shoe against a black treadmill belt makes
  heel/toe tracking harder, which is one reason distance and landmark
  placement must be reported honestly rather than assumed.
- **High-contrast straps/wraps:** the white marker straps and wraps
  may help a model find body segments in lab footage, but they may
  also distort landmark placement, and they will not be present in
  ordinary clinic use.
- **Transfer rule:** because laboratory clothing, the standardized
  shoe and marker straps may not transfer to clinic clothing and
  ordinary footwear, marker-free / clinic-attire robustness testing
  is required before any clinic claim.

### Phone placement in the lab

- **Participant faces:** a projection screen
- **Phone behind the treadmill sees:** the posterior view
  - Frontal plane of shank / shoe
  - No face
- **Primary phone view for lab validation:** posterior
- **Also supported by design:** front, oblique and side positions
  - See Camera positions above
  - Each requiring view-specific validation

### What may — and may not — be shared

- **May be shared publicly:** lab photos and setup descriptions
- **Never committed to this repository:** **participant
  MotionMonitor data/exports**
  - See `.gitignore` — research data and video formats are excluded

---

## Provisional measurement convention

- **Implemented as configuration:** `configs/default_convention.json`
- **Not hard-coded**, so it can be aligned with the laboratory
  configuration

| Parameter | Provisional value |
|---|---|
| Inversion | Positive (+) |
| Eversion | Negative (−) |
| Angle | Whole shoe relative to shank |
| Calibration | Static standing reference |
| Rotation sequence | Standard 3D sequence (configurable) |
| Initial contact | 20 N vertical-force threshold (configurable) |
| Unit | Degrees |

### Why this convention is provisional, but not a development blocker

- **What is already confirmed:** the physical laboratory setup —
  standardized shoe, Moticon insole, lateral-shin cluster, and the
  single anterior shoe-mounted cluster with no separate rearfoot or
  forefoot cluster — is confirmed current practice, not an open
  question.
- **What still needs alignment:** only the MotionMonitor software
  definition: segment name, axis/calibration landmarks, static-zero
  procedure, rotation sequence, sign convention, and whether the
  exported label should be shoe inversion or rearfoot inversion.
- **Why development can proceed:** every convention parameter above
  is implemented as named, versioned configuration rather than
  hard-coded values, and raw segment orientations/unconverted angles
  are preserved, so outputs can be re-derived after alignment
  without necessarily re-running pose tracking.
- **Simple case — sign only:** if this system reports inversion as
  +8° and MotionMonitor reports the same movement as −8°, the sign
  convention can be corrected in configuration without rebuilding
  the algorithm.
- **Simple case — zero offset only:** if the static calibration zero
  differs by a constant amount, that calibration offset can be
  subtracted in configuration.
- **Harder case — rotated axes:** if the segment axes themselves are
  defined from different landmarks, dorsiflexion/plantarflexion,
  inversion/eversion and internal/external rotation can leak into
  one another; that error varies with foot posture and stride phase,
  so it cannot be fixed by merely reversing the sign or subtracting
  a constant offset, and the axis definitions/rotation sequence
  must be matched to MotionMonitor.

---

## Quickstart

### Requirements

- **Python:** ≥ 3.10
- **Core package:** standard-library only

### Steps

1. **Install**
2. **Run the synthetic demo**
3. **Print the active convention**
4. **Run the tests**

```bash
pip install -e .
cai-gait demo --output-dir demo_output   # synthetic baseline-vs-cue demo
cai-gait convention                      # print active convention
python -m unittest discover -s tests -v  # run tests
```

### What the demo does

- **Data:** **synthetic data only**
- **Writes:**
  - `report.json`
  - `strides.csv`
  - `manifest.json`
- **Demonstrates the pipeline:**
  - Geometry
  - Force-event
  - Quality
  - MDC-comparison
- **It is not:** a validation result

---

## 📱 Try it on your iPhone now — web demo

**Open:** [`app/index.html`](app/index.html) over **HTTPS** in Safari
(GitHub Pages link below, once Pages is enabled).

- **What you get immediately:**
  - Live phone camera **or prerecorded-video upload** (MP4/MOV/WebM;
    skip the camera, scrub/pause, process the full video) with
    🔵 original / 🟣 MediaPipe model labels
  - Live pose overlay, angle graph and shoe-width meter while the
    person walks or the uploaded video plays
  - Camera-position selector: rear / front / oblique / side
  - **Single camera:** position only, tracks both legs, no right/left question
  - **Multiple cameras:** assign the right-leg camera and left-leg camera,
    and say which one this phone is
  - Shoe-width quality indicator with **≥100 px** guidance
  - Start/stop bout recording or full-upload processing; on stop it
    automatically prepares the composite side-by-side video,
    landmarks/angles CSV, summary JSON and report
  - Demo mode with a synthetic walker if camera/model are unavailable
- **Side view rule:** side must **never report inversion**; the app
  switches to timing + dorsiflexion/plantarflexion proxy instead.
- **Model selector in the app:**
  - **MediaPipe Pose:** runs **live in the browser now** (preview/timing).
  - **RTMPose WholeBody:** measurement model, runs **offline** on the
    recorded/uploaded video; the app shows the export flow and a
    copyable command using the uploaded filename.
    In-browser RTMW ONNX is ~129–229 MB before a detector and iOS
    Safari has no WebGPU path in ONNX Runtime Web, so it is not
    presented as live.
  - **RTMW3D:** Approach B monocular 3D, **wired and run offline**
    on Video 1 + Video 2 (rtmlib ONNX, community export of the
    official weights; ~369 MB, CPU-only, not live in Safari).
    100% detection, 97–100% quality coverage; its exploratory
    3D angle is very noisy at lab distance (SD 23–41°) and
    needs closer-range + Vicon/Bertec validation.
- **Honest limitation:** live MediaPipe has no big/small-toe separation,
  so the frontal value is an **unvalidated proxy for preview/timing only**.
  Measurement-grade analysis still uses the offline RTMPose pipeline
  (with RTMW3D as the exploratory monocular-3D candidate, whose 3D
  angle is very noisy at lab distance, SD 23–41°) and paired
  Vicon/Bertec validation.
- **Full instructions:** [app/README.md](app/README.md)

### GitHub Pages (one-time setup by the repo owner)

1. On GitHub, open **Settings → Pages**.
2. Under **Build and deployment**, choose **Deploy from a branch**.
3. Select branch **`main`** and folder **`/ (root)`**, then **Save**.
4. Wait for deployment, then open:
   `https://olubayode.github.io/CAI-Gait-Retraining-/app/`
5. In Safari, tap **Share → Add to Home Screen** for an app-like icon.

> Camera access in Safari requires HTTPS, so the GitHub Pages link
> (or another HTTPS host / localhost) is required — opening the raw
> HTML file from Downloads will not grant camera access.

---

## Live display + automatic saving

- **Two live routes now exist:**
  1. **iPhone web demo** (`app/index.html`, above): live preview,
     overlay and graph on the phone while the person walks, with
     automatic saving at the end of the bout. MediaPipe proxy only.
  2. **Offline computer pipeline:** record with the phone in the
     selected position, then run RTMPose or RTMW3D on a computer; `--display`
     shows the live side-by-side window while the computer processes
     the video, and outputs save automatically when processing ends.
- **Final-product goal:** a validated phone application with
  measurement-grade live feedback; that stage comes only after paired
  laboratory validation and a separate release decision. The web demo
  does not change that gate.

### Watch it work live

- **Add:** `--display`
- **A live window shows, updating as frames are processed:**
  1. Original walking
  2. Model overlay
  3. Live angle graph
- **Press `q`:** stops the display
  - The run continues
- **No display available (headless):**
  - It warns
  - And continues saving outputs

### What is saved automatically after every run

**Media** — in the output folder:

- `side_by_side.mp4`
- `side_by_side.gif`
- `overlay_h264.mp4`
  - Smooth, full source frame rate
  - With interpolated landmarks

**Data:**

- `landmarks.csv`
- `angles.csv`
- `stats.json`
- `manifest.json`

- **Skip the videos:** `--no-save-media`
- **Then regenerate** the graphs / CSVs / PDF / results page with
  `make_report.py` (see below)

```bash
python scripts/run_pose_test.py --adapter rtmpose_wholebody \
    --video lab.mp4 --label video1 --start 88 --end 108 \
    --crop 250,0,620,460 --view rear --display \
    --out outputs/video1_rtmpose
python scripts/make_report.py --outputs outputs --results results
```

---

## Results & downloads

- **[📊 Results page](results/README.md)**
  - Motion graphs
  - Synthetic per-position validation
  - Summary table
  - Side-by-side visuals
- **[⬇️ Summary CSV](results/data/summary_stats.csv)**
  - [Video 1 RTMPose landmarks](results/data/video1_rtmpose_landmarks.csv)
  - [Video 1 RTMPose angles](results/data/video1_rtmpose_angles.csv)
  - [Video 1 RTMW3D landmarks](results/data/video1_rtmw3d_landmarks.csv)
  - [Video 1 RTMW3D angles](results/data/video1_rtmw3d_angles.csv)
  - [Video 2 RTMPose landmarks](results/data/video2_rtmpose_landmarks.csv)
  - [Video 2 RTMPose angles](results/data/video2_rtmpose_angles.csv)
  - [Video 2 RTMW3D landmarks](results/data/video2_rtmw3d_landmarks.csv)
  - [Video 2 RTMW3D angles](results/data/video2_rtmw3d_angles.csv)
  - [Synthetic views](results/data/synthetic_views.csv)
- **Docs:**
  - [🧭 Research strategy](docs/RESEARCH_STRATEGY.md)
  - [🏗️ Architecture](docs/ARCHITECTURE.md)
  - [✅ Validation plan](docs/VALIDATION_PLAN.md)
  - [🗺️ Roadmap](docs/ROADMAP.md)
  - [🧾 Build log 26–27 Dec 2026](docs/BUILD_LOG_2026-12-27.md)

---

## Repository layout

<details>
<summary>Full repository layout</summary>

```
configs/    measurement-convention configuration
docs/       research strategy, architecture, validation plan, roadmap, figures/ (diagram images)
src/cai_gait/
  convention.py   configurable sign/calibration/sequence/threshold
  landmarks.py    shared landmark schema for all adapters
  geometry.py     2D projected angle + 3D relative rotation
  events.py       force-threshold and kinematic gait events
  quality.py      quality gating, coverage
  comparison.py   baseline vs cue with MDC band
  adapters.py     real RTMPose WholeBody (A) + RTMW3D (B) +
                  MediaPipe baseline adapters; triangulation (C) stub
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

</details>

---

## Pose models (optional extras)

### What is wired in

- **Approach A:** RTMPose / RTMW WholeBody
  - Via rtmlib + ONNX Runtime
  - Real adapter
- **Approach B:** RTMW3D monocular 3D
  - Via rtmlib `RTMPose3d` + ONNX Runtime (no mmpose/mmcv stack)
  - Community ONNX export of official RTMW3D-x Cocktail14 weights
    (~369 MB auto-download; provenance in run manifest)
  - Real adapter; run on Video 1 + Video 2 — see results page
  - 2D proxy slightly less extreme than RTMPose at lab distance;
    exploratory 3D roll angle very noisy (SD 23–41°), unvalidated
- **Baseline:** MediaPipe Pose Landmarker
  - Real adapter
- **Core package:** remains standard-library only

### Install and run

```bash
pip install -e ".[pose]"       # RTMPose WholeBody + RTMW3D (rtmlib ONNX)
pip install -e ".[mediapipe]"  # MediaPipe baseline (+ model bundle, see adapters.py)
python scripts/run_pose_test.py --adapter rtmpose_wholebody \
    --video examples/lab_video1_walking_88-108s.mp4 --label video1 \
    --crop 170,0,500,460 --person-box 50,10,260,430 --out outputs/video1
python scripts/run_pose_test.py --adapter rtmw3d \
    --video examples/lab_video1_walking_88-108s.mp4 --label video1 \
    --out outputs/video1_rtmw3d   # RTMW3D monocular 3D (Approach B, offline)
python scripts/make_synthetic.py --out outputs/synthetic
python scripts/make_report.py --outputs outputs --results results  # graphs+CSVs+report
python scripts/make_side_by_side.py  # side-by-side videos + README GIFs (H.264)
```

### First test on across-the-room lab footage (2026-12-27)

- **Detection:** all three models (RTMPose WholeBody, RTMW3D and
  MediaPipe Pose) track the participant in 100% of sampled frames
  after cropping
- **Limiting factor:** the shoe spans only ~5-16 px
  - So the frontal-plane angle proxy is dominated by landmark noise
    - SD 8-18° for RTMPose
    - RTMW3D quality coverage 100% / 97% (left / right) on both
      videos, but its exploratory 3D angle is very noisy
      (SD 23–41°)
    - MediaPipe has no big/small-toe separation at all
- **Needed:** a closer phone view
  - Synthetic recovery tests: 1 px landmark noise costs ~4° MAE at
    16 px shoe width, but only ~0.6° at 120 px
- **See:** `docs/ARCHITECTURE.md`

---

## Status

- **Stage:** offline prototype with real pose adapters
- **Models run so far:** RTMPose WholeBody, RTMW3D (monocular 3D,
  Approach B) and MediaPipe Pose have all been run offline on
  Video 1 and Video 2 (100% detection for all three; RTMW3D quality
  coverage 100% / 97% left / right on both videos, with a very noisy
  exploratory 3D angle, SD 23–41°, at lab distance)
- **Validation:** against the laboratory reference has **not yet been
  performed**
- **Proposed error gates** in `docs/VALIDATION_PLAN.md`:
  - Prospective engineering targets
  - Not published clinical standards
- **Illustrative numbers:** labelled hypothetical

## License

Apache-2.0 (see `LICENSE`).
