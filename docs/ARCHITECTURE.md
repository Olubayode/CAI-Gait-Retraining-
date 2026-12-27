# Technology Architecture

> 🧾 See also: [Build log 26–27 Dec 2026](BUILD_LOG_2026-12-27.md) — everything built, key results, milestones, and next questions in sequence.

> **Summary:** One downstream pipeline serves every capture approach.
>
> - **Input:** phone video, from a flexible camera position.
> - **Middle:** a pose adapter emits one shared landmark schema.
>   - **Models wired:** MediaPipe Pose (baseline / live browser preview),
>     RTMPose WholeBody (Approach A, offline 2D comparator), and
>     RTMW3D (Approach B, offline monocular 3D via rtmlib community ONNX).
>   - **Not wired:** calibrated triangulation (Approach C) remains a stub.
> - **Output:** biomechanics, personalized assessment, and a research-only report.
> - **Order:** offline recorded-video analysis and laboratory validation come first.
>   - Live feedback comes later.

---

## At a glance

| Item | Design |
|---|---|
| **Capture starting point** | 1080p / 60 fps, main lens, fixed tripod |
| **Camera position** | Flexible — rear, rear-oblique, front, front-oblique, or side, on either side |
| **Landmarks** | Knee, ankle, heel, big toe, small toe |
| **Pose models** | MediaPipe Pose (baseline); RTMPose WholeBody (Approach A, offline 2D); RTMW3D (Approach B, offline monocular 3D via rtmlib community ONNX); calibrated triangulation (Approach C, stub) |
| **Measurement** | Shoe-relative-to-shank angle at initial contact |
| **Assessment** | Baseline vs cue, judged against an MDC band |
| **Output status** | Report + run manifest, research-only |

---

## Visual overview

**System architecture flowchart**

![System architecture flowchart](figures/architecture_flowchart.svg)

**Supported camera positions**

![Supported camera positions](figures/camera_positions.svg)

### System flow

```mermaid
flowchart LR
    CAP["Capture<br/>phone video, 1080p/60fps starting point,<br/>fixed tripod, flexible camera position"] --> ING["Ingest<br/>preserve real frame timestamps,<br/>flag dropped frames"]
    ING --> POSE["Pose adapter<br/>A RTMPose WholeBody 2D /<br/>B RTMW3D monocular 3D (offline) /<br/>C triangulation (stub) / MediaPipe Pose"]
    POSE --> LM["Landmarks<br/>knee, ankle, heel,<br/>big toe, small toe"]
    LM --> QC["Quality control<br/>confidence, visibility,<br/>frame gaps, coverage"]
    QC --> BIO["Biomechanical engine<br/>initial contact, strides,<br/>shoe-relative-to-shank angle"]
    BIO --> ASSESS["Personalized assessment<br/>baseline vs cue, MDC band"]
    ASSESS --> REPORT["Report + run manifest<br/>research-only"]
```

**How to read the flow:**

1. **Capture** the phone video.
2. **Ingest** it without losing real frame timing.
3. **Estimate pose** through one interchangeable adapter.
4. **Check quality** before measuring anything.
5. **Measure** initial contact, strides, and the shoe-relative-to-shank angle.
6. **Assess** baseline vs cue.
7. **Report** the result, with a run manifest.

---

## Design principles

1. **One downstream pipeline.**
   - Every capture approach emits the same landmark schema.
   - Biomechanics, assessment, and retraining logic never change
     when the camera configuration does.

2. **Convention as configuration.**
   - **Versioned settings:** sign, calibration offset, rotation sequence,
     and force threshold.
   - **Preserved:** raw / unconverted angles.
   - **Why:** outputs can be re-derived after alignment with the
     laboratory configuration, without re-running tracking.

3. **Honest uncertainty.**
   - Quality gating excludes unusable strides, with recorded reasons.
   - Comparisons inside the noise band are reported as
     **within-noise / indeterminate**.
   - They are never reported as success or failure.

4. **Offline first.**
   - Recorded-video analysis comes first.
   - Laboratory validation comes next.
   - Any live feedback comes after both.

5. **Markerless by design.**
   - Each model — MediaPipe Pose, RTMPose WholeBody, and RTMW3D —
     estimates anatomical landmarks.
   - It does not estimate laboratory reflective markers.
   - It must be tested in marker-free, clinic-like attire
     before any clinic claim.

---

## Components

### 1. Capture and ingest

#### Camera position

**Supported positions:**

- Rear (posterior)
- Rear-oblique
- Front
- Front-oblique
- Side (sagittal), on either side

| Position | Role | Notes / limits |
|---|---|---|
| **Rear (posterior)** | Primary **for lab validation** | — |
| **Rear-oblique** | The pilot comparison | Less far-foot occlusion |
| **Front / front-oblique** | Also see the frontal plane | Capture the face (privacy); occluded by the screen in the lab |
| **Side (sagittal)** | Gait timing (initial contact / toe-off); dorsiflexion / plantarflexion; heel/ankle gross motion and step rhythm | **Must never report inversion:** frontal-plane roll is nearly invisible from the side, so the quality gate rejects inversion rather than inventing a number |

**Why posterior is primary for lab validation:**

- The participant faces the projection screen.
- A phone behind the treadmill sees the shank/shoe frontal plane.
- No face is captured.
- There is no screen occlusion.

**Rules that apply to every position:**

- **No view is assumed equally accurate.**
  - Each position requires its own validation
    against the laboratory reference.
- **The active view is recorded** in the run manifest.
- **Exact height / distance** are pilot-selected per view, not
  invented from the literature, and the phone must fit between the
  existing Vicon/Basler sightlines without blocking them.
- **Side-view rule (applies everywhere):** a side/sagittal camera
  must never report inversion/eversion or any frontal-plane roll
  angle, because roll is nearly invisible from the side; the quality
  gate rejects inversion and reports no inversion number. What a
  side camera reports instead is gait timing (initial-contact and
  toe-off estimates), dorsiflexion/plantarflexion, and heel/ankle
  gross motion / step rhythm, each requiring its own validation.

#### Practical takeaway for the lab

> **Source:** synthetic multi-position testing.
>
> - **Known truth:** -4..+12° at initial contact.
> - **Landmark noise:** 1.5 px.

| Position | Result | Use |
|---|---|---|
| **Rear** | MAE 2.11° | Measurement position |
| **Front** | MAE 1.68° | Measurement position |
| **Rear-oblique** | 5.50° -> 3.89° with azimuth correction | Usable, with azimuth correction |
| **Front-oblique** | 13.06° -> 9.45° corrected | Needs care — perspective error remains large |
| **Side** | 0% coverage **for inversion**; the gate rejects inversion on all strides | **Never reports inversion;** reports timing, dorsiflexion/plantarflexion and gross motion instead |

**How far to take this:**

- This is a synthetic geometry / view-sensitivity baseline only.
- Replace it view by view with real per-position validation.
- **Per-view motion graphs and CSVs:** [`results/README.md`](../results/README.md)

#### Camera count and leg assignment

**Code:** `src/cai_gait/cameras.py`

| Setup | What the user selects | What each camera tracks |
|---|---|---|
| **Single camera** | Only the position | **Both legs** |
| **Multiple cameras** | Which camera focuses on the right leg, and which on the left leg | Its assigned leg |

**Single camera:**

- The user selects only the position.
- That camera tracks **both legs**.
- No right/left camera question is ever asked.
- A single camera must focus on both legs.

**Multiple cameras:**

- The user assigns which camera focuses on the right leg
  and which on the left leg.
- Each position is selectable independently.
- **Defaults:** rear-oblique on each leg's own side.
- Multi-camera setups must cover both legs.

**Recorded in the run stats / manifest:**

- The resolved `camera_setup`:
  - count
  - per-camera view + focus leg
  - leg assignment
- `this_camera`

#### Capture settings and ingest

- **Starting point:** 1080p at 60 fps.
- **Lens:** main lens.
- **Mount:** fixed tripod.
- **Timestamps:** ingest preserves real per-frame timestamps.
- **Dropped frames:** flagged.
- **Never synthesized:** timestamps are never synthesized from nominal fps.

#### Synchronization with the laboratory system

1. Start phone recording when laboratory recording starts, so the
   two recordings begin at approximately the same moment.
2. Include a brief visible sync event (for example a flash, clap or
   small jump) before walking, because simultaneous start alone
   still leaves unknown human/device latency that can amount to a
   few hundred milliseconds.
3. Measure and correct the exact offset afterwards, because at
   initial contact even a 2–3 phone-frame timing error can change
   the angle being compared.
4. Cross-check the foot-strike pattern against the Bertec force data
   as an independent alignment check.

---

### 2. Pose adapters

**Code:** `adapters.py`

| Approach | Model | Status | Role |
|---|---|---|---|
| **A** | RTMPose WholeBody (2D) | Implemented | 2D comparator |
| **B** | RTMW3D monocular 3D | Implemented offline via rtmlib community ONNX | Main development candidate |
| **C** | Calibrated triangulation | Stub — not integrated yet | Two synchronized cameras |
| **Baseline** | MediaPipe Pose | Implemented | Detection / timing baseline, not an angle source |

#### A — RTMPose WholeBody (2D comparator), implemented

- **Stack:** rtmlib + ONNX Runtime.
- **Mode:** balanced mode.
  - RTMW-dw-x-l WholeBody, 256x192.
  - YOLOX detector skipped when a fixed person box is supplied.
- **Foot keypoints:** WholeBody keypoints include heel / big toe / small toe.
  - Standard 17-keypoint models do not.
- **Install:** optional extra `.[pose]`.
- **Weights:**
  - Auto-download to the rtmlib cache.
  - Never committed.
- **Offline command:**
  `python scripts/run_pose_test.py --video "YOUR_SAVED_VIDEO.mp4" --adapter rtmpose_wholebody --view rear --display`
  (the RTMW3D counterpart is `--adapter rtmw3d`; see Approach B
  below. In the phone web app both RTMPose WholeBody and RTMW3D
  are offline selector workflows, with MediaPipe Pose as the live
  preview.)

#### B — RTMW3D monocular 3D, implemented offline

- **Role:** main development candidate.
- **Depth:** inferred, not measured.
- **Integration:** wired 2026-12-27 via rtmlib `RTMPose3d` +
  ONNX Runtime — no mmpose/mmcv stack required.
  - Community ONNX export of the official RTMW3D-x Cocktail14
    weights (~369 MB, auto-downloaded, never committed;
    provenance recorded in each run manifest).
  - Fixed person box skips the detector, as in Approach A.
  - Landmarks: x/y image pixels (comparable with Approach A)
    plus root-relative z in metres; exploratory 3D frontal
    roll in `angles.csv` (`angle_3d_deg`), axes unvalidated
    against MotionMonitor.
- **First real runs (both rear view, lab distance):**
  - Video 1 (300 frames): 100% detection, coverage
    100%/97% L/R, shoe width 16.4/8.2 px, 2D IC median
    +3.71°/+34.06°, 3D IC median −3.09°/+48.13°
    (3D SD 23.0°/39.5°).
  - Video 2 (74 frames): 100% detection, coverage
    100%/97%, shoe width 15.2/7.6 px, 2D IC median
    +0.23°/+30.3°, 3D IC median −14.75°/+40.3°
    (3D SD 30.5°/40.8°).
  - **Plain meaning:** detection/tracking plumbing works and
    the 2D proxy is slightly less extreme than RTMPose WholeBody, but
    inferred depth at ~8–16 px shoe width is far too noisy
    to use as a 3D angle. No accuracy ranking without
    paired Vicon/Bertec ground truth.
- **Offline command:**
  `python scripts/run_pose_test.py --video "YOUR_SAVED_VIDEO.mp4" --adapter rtmw3d --view rear --display`
- **App selector status:** RTMW3D is selectable in the phone web app
  (`app/index.html`) as a wired offline workflow — it is not live in
  Safari, the live overlay remains MediaPipe Pose preview, and
  selecting RTMW3D shows the offline export flow with the
  `--adapter rtmw3d` command filled in.

<details>
<summary><strong>What was checked on 2026-12-27</strong></summary>

- **Exists:** RTMW3D exists in OpenMMLab MMPose
  (`projects/rtmpose3d`, Apache-2.0).
- **Weights:** L/X weights trained on Cocktail14.
- **Keypoints:** 133 keypoints, including the six foot points.
- **Output:** root-relative 3D output (z in metres).
- **Official route:** needs the mmpose/mmcv stack.
- **Community ONNX exports:** exist, but are unofficial.
- **Unvalidated:** foot-landmark accuracy for shoe orientation
  is unvalidated.

</details>

#### C — Calibrated triangulation (stub)

- **Status:** stub — not integrated yet. This is the only stub
  adapter; MediaPipe Pose, RTMPose WholeBody, and RTMW3D are all
  wired and have been run on recorded video.
- **Capture:** two synchronized cameras.
- **Separation:** wider separation generally improves depth sensitivity.
  - **Illustrative geometry:** 30 cm separation at 2.0 m subtends
    only ~8.6° between viewing rays.
- **Preferred:** adjustable separation, over a narrow fixed stereo bar.

#### MediaPipe Pose, implemented

- **Model:** Pose Landmarker (Tasks API, heavy model bundle).
- **Foot landmarks:** heel + one foot-index landmark.
  - No big/small-toe separation.
- **Consequence:**
  - `small_toe` is derived.
  - It is flagged not-visible.
  - Quality gating rejects MediaPipe transverse foot lines
    for angle measurement.
- **Role:** a detection/timing baseline, not an angle source.

#### First lab-video test (2026-12-27)

<details>
<summary><strong>Setup, numbers, and conclusion</strong></summary>

**Setup:**

- Video 1: a 20 s walking segment from a public test-run lab video,
  rear view, cropped to the participant, every 2nd frame —
  300 sampled frames.
- Video 2: a short rear-view clip of about 2.5 s, cropped to the
  participant, every frame — 74 frames.
- All three wired models were run on both videos: MediaPipe Pose,
  RTMPose WholeBody, and RTMW3D (offline via rtmlib community ONNX).

**What worked:**

- All three models — MediaPipe Pose, RTMPose WholeBody, and
  RTMW3D — detected the participant in 100% of sampled frames
  in both Video 1 and Video 2.
- RTMPose WholeBody foot confidence averaged 0.73–0.79, with
  quality coverage of 100% / 100% (left / right) in both videos.
- RTMW3D quality coverage was 100% / 97% (left / right) in
  Video 1 and 100% / 97% (left / right) in Video 2.
- MediaPipe Pose quality coverage was 0% / 0% in both videos,
  by design: its derived small-toe point is gated out, so it
  remains a detection / timing baseline, not an angle source.

**RTMW3D results in full (left / right):**

| Video | Detection | Quality coverage | Median shoe width | 2D initial-contact median | Exploratory 3D initial-contact median | 3D angle SD |
|---|---|---|---|---|---|---|
| **Video 1** (300 frames) | 100% | 100% / 97% | 16.4 / 8.2 px | +3.71° / +34.06° | −3.09° / +48.13° | 23.0° / 39.5° |
| **Video 2** (74 frames) | 100% | 100% / 97% | 15.2 / 7.6 px | +0.23° / +30.30° | −14.75° / +40.30° | 30.5° / 40.8° |

**What did not work:**

- Median shoe width was only about 6–16 px for RTMPose WholeBody
  and RTMW3D (across-the-room camera), far below the ≳100 px
  target.
- Right-foot initial-contact medians were implausibly large for
  both RTMPose WholeBody (+39.81° in Video 1, +31.83° in Video 2)
  and RTMW3D (2D +34.06° / +30.30°; exploratory 3D
  +48.13° / +40.30°).
  - **Why:** a few pixels of vertical toe offset
    over a ~7 px transverse line.
- The RTMW3D exploratory 3D angle was very noisy at this lab
  distance (SD 23.0–40.8° across legs and videos), so inferred
  depth cannot yet be used as a 3D angle.

**Synthetic closer-view follow-up (all three models):** on the
rendered mannequin (shoe ~102.5 px, truth −4° to +12°), RTMW3D
detected 180/180 frames with quality coverage 0% / 14.4%
(left / right), model shoe width 40.6 / 56.2 px, 2D angle MAE
23.6° / 43.5° and exploratory 3D MAE 80.4° / 72.2° vs truth.
RTMPose MAE was 28.7° / 36.8°; MediaPipe detected 0%. Mannequin
realism limits apply — not real-person accuracy evidence.

**Conclusion:**

- These videos verify detection/overlay plumbing for MediaPipe
  Pose, RTMPose WholeBody, and RTMW3D, not angle accuracy.
- A closer phone view is required: shoe ≳100 px wide, followed
  by paired Vicon/Bertec validation before any accuracy ranking.

</details>

**Synthetic recovery** (`synthetic.py`) **quantifies this:**

> **Landmark noise:** 1 px, unless stated otherwise.

| Shoe width | Angle error |
|---|---|
| 16 px | ~4.1° MAE |
| 30 px | ~2.2° MAE |
| 120 px | ~0.6° MAE |
| — (zero noise) | Exact recovery |

#### Product configurations

| Configuration | Hardware |
|---|---|
| **A** | Single smartphone |
| **B** | Phone plus external stereo attachment |
| **C** | Distributed multi-camera |

- **Not the same labels as the pose approaches:** configuration B
  (phone plus external stereo attachment) is a hardware
  configuration, whereas Approach B is RTMW3D monocular 3D from
  one camera, wired offline via rtmlib community ONNX; Approach A
  is RTMPose WholeBody, the MediaPipe Pose baseline is separate,
  and Approach C calibrated triangulation remains a stub.
- **Standard vision:** one smartphone, for accessible assessment.
- **Enhanced vision:** adds cameras, for precision.
- **Existing depth-camera hardware**
  (e.g. OAK-D, RealSense, ZED class devices):
  - A reference example only.
  - Not plug-and-play.

---

### 3. Geometry

**Code:** `geometry.py`

#### 2D projected frontal-plane angle

- **Definition:** foot transverse line (lateral→medial) tilt
  minus shank tilt from vertical.
- **Sign:** inversion positive internally.
- **Mirroring:** anatomical medial/lateral labelling makes
  left/right mirroring correct.

**Limits — this is a projected proxy:**

- Heel/toe points do not define a complete anatomical foot frame.
- Knee/ankle do not define full 3D shank orientation.
- A 5° inversion difference is visually small, so these are
  first-order threats:
  - perspective
  - footwear
  - blur
  - landmark error

#### 3D relative rotation

- **Current source:** RTMW3D (Approach B, wired offline via
  rtmlib community ONNX) supplies root-relative 3D landmarks and
  an exploratory 3D frontal roll (`angle_3d_deg` in `angles.csv`).
  In Video 1 and Video 2 that 3D angle was very noisy at lab
  distance (SD 23.0–40.8°) and its axes are unvalidated against
  MotionMonitor, so it is research-only and must not be read as
  the laboratory inversion construct.
- **Frames:** orthonormal segment frames.
- **Rotation:** `R_shank^T @ R_shoe`
- **Decomposition:** a configurable Euler sequence.

**Axis alignment is not optional:**

- **Only an axis direction flipped:** the same movement may read
  +8° in one convention and −8° in the other, and reversing the sign
  in configuration fixes it.
- **Only the zero/calibration position different:** the angles may be
  consistently offset (for example by 3°), and subtracting the
  calibration offset in configuration fixes it.
- **Axes themselves rotated relative to each other:** if segment axes
  are defined from different landmarks, rotations leak/mix between
  dorsiflexion/plantarflexion, inversion/eversion and
  internal/external rotation; for example, true 8° inversion with
  20° plantarflexion and a 10°-tilted inversion axis could appear as
  roughly 11–12° of inversion.
- **Why that matters:** axis-leakage error varies with foot posture
  and stride phase, so it is not a constant offset and cannot be
  fixed by a sign flip; the axis definitions and rotation sequence
  must match the laboratory model, or the angle must be recomputed
  from raw marker trajectories/segment orientations using the
  laboratory convention.
- **Plain-language version:** the axes are the directions for the
  foot nodding up/down, the sole tilting in/out, and the toes
  turning in/out; if those directions are misaligned, the movements
  leak into each other.

---

### 4. Gait events

**Code:** `events.py`

| Source | Method | Status |
|---|---|---|
| **Reference** | Vertical-force threshold crossing | Provisionally 20 N, configurable |
| **Phone-only** | Kinematic proxy (heel-height minima baseline) | To be validated against force events |

- **Reference detail:** interpolation and a refractory period.
- **Phone-only detail:** timing error is reported
  when it is validated against force events.

---

### 5. Quality and assessment

**Code:** `quality.py`, `comparison.py`

#### Quality gating

- **Per-frame gating** on:
  - landmark visibility / confidence
  - frame gaps
  - shoe width in pixels, because a shoe spanning only a few pixels
    cannot support a trustworthy frontal-plane angle even when the
    model is confident
- **Coverage** — the fraction of usable strides —
  is a required metric, because silently dropping difficult strides
  would make accuracy look better than it is.
- **Side-view gating is absolute for inversion:** from a side camera
  the gate rejects inversion on every stride and the system reports
  no inversion number; side output is limited to timing,
  dorsiflexion/plantarflexion and gross motion.
- **Uncertainty rule:** insufficient evidence produces quality flags
  and an indeterminate verdict, never a confident wrong angle.

#### Baseline vs cue

- **Compared:** mean angle at initial contact.
- **Judged against:** an MDC95 noise band from repeatability data.
  - The stride-variability estimate is a placeholder
    until test–retest data exist.

#### Secondary metric candidate

- **Metric:** mean frontal-plane angle over the first 10% of stance.
- **Why:** potentially more robust to small event-timing errors.

---

### 6. Data and reproducibility

#### Run manifest

**The run manifest records:**

- Convention (with hash)
- Adapter (`mediapipe_pose`, `rtmpose_wholebody`, or `rtmw3d`;
  for RTMW3D the manifest also records the rtmlib community ONNX
  model URL / provenance)
- Inputs
- Outputs
- Package / Python versions
- Research-only status

#### Laboratory export package

**Needed for alignment:**

- Marker trajectories
- Static calibration trial
- Calculated angle waveform
- Force data and event labels
- Timestamps / sampling rates
- Model / segment configuration

> **Not enough:** a final-angle-only export cannot support
> axis realignment.

#### Privacy boundary

> **Participant MotionMonitor data/exports are never committed
> to this public repository.**

- **May be public:** lab setup descriptions / photos.
- **May not be public:** participant data.
- **Enforced by:** `.gitignore` excludes data directories
  and video/motion-capture formats.

---

## Software stack

| Layer | Choice |
|---|---|
| **Core** | Python (standard-library core) |
| **Analysis** | NumPy/SciPy, as needed |
| **Pose models** | Optional pose extras, behind adapters: MediaPipe Pose; RTMPose WholeBody and RTMW3D via rtmlib + ONNX Runtime (RTMW3D uses a community ONNX export of the official weights, ~369 MB, auto-downloaded and never committed) |
| **CI** | GitHub Actions, running the test suite and synthetic demo |
| **Python versions in CI** | 3.10–3.12 |
