# Pose-test results — graphs, videos and downloadable data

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
| Video 2 (2.5 s rear) · RTMPose | 74 | 100% / 100% | 12.7 / 6.3 | 10.93 / 31.83 |
| Video 2 (2.5 s rear) · MediaPipe | 74 | 0% / 0% | 2.6 / 2.2 | 29.93 / 71.51 |
| Video 2 (2.5 s rear) · RTMW3D (monocular 3D) | 74 | 100% / 97% | 15.2 / 7.6 | 0.23 / 30.3 |
| Video 1 (20 s rear) · RTMPose WholeBody | 300 | 100% / 100% | 12.3 / 7.2 | 9.4 / 39.81 |
| Video 1 (20 s rear) · MediaPipe | 300 | 0% / 0% | 2.3 / 3.0 | -17.14 / 63.68 |
| Video 1 (20 s rear) · RTMW3D (monocular 3D) | 300 | 100% / 97% | 16.4 / 8.2 | 3.71 / 34.05 |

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

### 3.7 Practical conclusions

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
  - Shoe width median **102.5 px**.
  - Known inversion −4° to +12° per frame/side.
  - 180 frames.
- **What was run:**
  - All three models (RTMPose, MediaPipe and RTMW3D) were run on the rendered video.
- **Files:**
  - **Video:** [synthetic_closer_rear.mp4](../examples/synthetic_closer_rear.mp4)
  - **Data:** [CSV](data/synthetic_closer_models.csv)
  - **Regenerate:** `python scripts/make_synthetic_closer_models.py`

### 5.3 Results

| Model | Side | Frames detected | Quality coverage | Model shoe width median (px) | Angle MAE vs truth (°) | Bias (°) | Correlation with truth |
|---|---|---|---|---|---|---|---|
| rtmpose_wholebody | left | 180/180 (100.0%) | 100.0% | 49.2 | 28.74 | -28.6 | -0.571 |
| rtmpose_wholebody | right | 180/180 (100.0%) | 87.8% | 37.5 | 36.76 | -34.34 | 0.087 |
| mediapipe_pose | left | 0/180 (0.0%) | 0.0% | — | — | — | — |
| mediapipe_pose | right | 0/180 (0.0%) | 0.0% | — | — | — | — |
| rtmw3d | left | 180/180 (100.0%) | 0.0% | 40.6 | 23.6 | -4.04 | -0.238 |
| rtmw3d | right | 180/180 (100.0%) | 14.4% | 56.2 | 43.46 | -25.32 | -0.235 |

### 5.4 Plain meaning — read this before quoting the numbers

#### RTMPose

- **Detection:**
  - **Detects and tracks the rendered person in 100% of frames.**
  - Even on a cartoon mannequin.
- **Quality coverage:**
  - 88–100%.
- **Landmark placement:**
  - Its big/small-toe landmarks land well inside the rendered shoe.
  - Model shoe width ~38–49 px vs 102.5 px ground truth.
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

#### RTMW3D

- **Detection:** 180/180 frames (100%) on the rendered mannequin.
- **Quality coverage:** 0.0% left / 14.4% right — the quality gate rejects almost every frame, correctly.
- **Model shoe width:** 40.6 px left / 56.2 px right vs 102.5 px ground truth; toe landmarks land inside the rendered shoe, like RTMPose.
- **2D projected angle:** MAE 23.6° left / 43.46° right, bias -4.04° / -25.32°, correlation -0.238 / -0.235 — no recovery of the known truth.
- **Exploratory 3D angle:** MAE 80.43° left / 72.21° right, SD 80.03° / 71.79° — inferred depth makes it far worse on this mannequin, not better.
- **Watch:** [![RTMW3D synthetic closer preview](../examples/synthetic_closer_rtmw3d_side_by_side.gif)](../examples/synthetic_closer_rtmw3d_side_by_side.mp4)
- **Conclusion for RTMW3D:** finds the rendered person, does not recover shoe roll at >100 px on a mannequin. Mannequin realism limits apply exactly as for RTMPose/MediaPipe; this neither validates nor condemns RTMW3D on real people.

#### Honest conclusion

- **What this test does not show:**
  - A rendered mannequin is not a valid stand-in for a real person for pose-model accuracy.
  - It does **not** prove any of the three models (RTMPose,
    MediaPipe or RTMW3D) measures inversion accurately at &gt;100 px.
- **What this test does show:**
  - Detection plumbing works at closer range for RTMPose and RTMW3D (both 100%); neither recovers the angle on the mannequin, and RTMW3D inferred depth is far noisier still.
  - All three models have now been run on this video, so the table above is the full three-model closer-view comparison.
- **What would answer the question:**
  1. A real closer phone recording (shoe ≥100 px).
  2. Validated against Vicon/Bertec on the same strides.
- **What still stands:**
  - The synthetic *geometry* result.
  - If landmarks were placed with ~1 px error, angle error at 120 px shoe width would be ~0.59° MAE.
  - The open question is landmark placement on real shoes, not the maths.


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
| Video 2 (2.5 s rear) · RTMPose | [video2_rtmpose_landmarks.csv](data/video2_rtmpose_landmarks.csv) | [video2_rtmpose_angles.csv](data/video2_rtmpose_angles.csv) |
| Video 2 (2.5 s rear) · MediaPipe | [video2_mediapipe_landmarks.csv](data/video2_mediapipe_landmarks.csv) | [video2_mediapipe_angles.csv](data/video2_mediapipe_angles.csv) |
| Video 2 (2.5 s rear) · RTMW3D (monocular 3D) | [video2_rtmw3d_landmarks.csv](data/video2_rtmw3d_landmarks.csv) | [video2_rtmw3d_angles.csv](data/video2_rtmw3d_angles.csv) |
| Video 1 (20 s rear) · RTMPose WholeBody | [video1_rtmpose_landmarks.csv](data/video1_rtmpose_landmarks.csv) | [video1_rtmpose_angles.csv](data/video1_rtmpose_angles.csv) |
| Video 1 (20 s rear) · MediaPipe | [video1_mediapipe_landmarks.csv](data/video1_mediapipe_landmarks.csv) | [video1_mediapipe_angles.csv](data/video1_mediapipe_angles.csv) |
| Video 1 (20 s rear) · RTMW3D (monocular 3D) | [video1_rtmw3d_landmarks.csv](data/video1_rtmw3d_landmarks.csv) | [video1_rtmw3d_angles.csv](data/video1_rtmw3d_angles.csv) |

### 6.3 Synthetic CSVs

- **Synthetic ground-truth recovery experiment:**
  - [synthetic_recovery.csv](data/synthetic_recovery.csv)
- **All three models (RTMPose, MediaPipe and RTMW3D) on the rendered closer-view synthetic video:**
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
python scripts/run_pose_test.py --adapter rtmpose_wholebody --video <video> \
    --label video1 --start 88 --end 108 --crop 170,0,500,460 \
    --person-box 50,10,260,430 --stride 2 --out outputs/video1_rtmpose
python scripts/make_report.py --outputs outputs --results results
python scripts/make_synthetic_views.py --skip-videos
python scripts/make_side_by_side.py   # side-by-side videos + README GIFs
```

</details>

<!-- synthetic-views:start -->
---

## 8. Synthetic multi-position validation (known ground truth)

> **Practical takeaway:**
>
> - **Rear and front:** the measurement positions.
> - **Rear-oblique:** usable with correction.
> - **Front-oblique:** needs care.
> - **Side:** must never report inversion, because frontal-plane
>   roll is nearly invisible sagittally and the quality gate rejects
>   inversion; side instead reports gait timing (initial-contact and
>   toe-off estimates), dorsiflexion/plantarflexion, and heel/ankle
>   gross motion / step rhythm.

### 8.1 How the experiment was run

1. **Render:**
   - Synthetic walking videos were rendered from five phone positions.
   - Known inversion (-4..+12° at initial contact).
2. **Project:**
   - Synthetic 3D landmarks were projected into each view.
3. **Add noise:**
   - Landmark noise (1.5 px) added.
4. **Measure:**
   - The production geometry/quality pipeline was run per view.
   - No pose model is run in this section: RTMPose, MediaPipe
     and RTMW3D results are the real-video results in §1–§6
     above, and this synthetic section tests the geometry and
     camera position only.

### 8.2 🎬 Synthetic video library (all five positions)

| Camera position | Preview (GIF — click for MP4) | Synthetic result |
|---|---|---|
| **Rear** | [![Rear synthetic preview](../examples/synthetic_rear_side_by_side.gif)](../examples/synthetic_rear_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_rear_side_by_side.mp4) | MAE 2.11° — measurement position |
| **Front** | [![Front synthetic preview](../examples/synthetic_front_side_by_side.gif)](../examples/synthetic_front_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_front_side_by_side.mp4) | MAE 1.68° — measurement position |
| **Rear-oblique (right)** | [![Rear-oblique (right) synthetic preview](../examples/synthetic_rear-oblique-right_side_by_side.gif)](../examples/synthetic_rear-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_rear-oblique-right_side_by_side.mp4) | MAE 5.50° → 3.89° corrected — usable with correction |
| **Front-oblique (right)** | [![Front-oblique (right) synthetic preview](../examples/synthetic_front-oblique-right_side_by_side.gif)](../examples/synthetic_front-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_front-oblique-right_side_by_side.mp4) | MAE 13.06° → 9.45° corrected — needs care |
| **Side (right)** | [![Side (right) synthetic preview](../examples/synthetic_side-right_side_by_side.gif)](../examples/synthetic_side-right_side_by_side.mp4)<br>[▶ Watch MP4](../examples/synthetic_side-right_side_by_side.mp4) | 0% inversion coverage, gate-rejected — **never reports inversion**; reports timing, dorsiflexion/plantarflexion and gross motion instead |

- **Each synthetic side-by-side shows:**
  1. Original synthetic walking.
  2. Landmark/segment overlay.
  3. Live graph of recovered angle vs known ground truth.
- **Plain synthetic view clips:**
  - [front](../examples/synthetic_front_view.mp4)
  - [side](../examples/synthetic_side-right_view.mp4)
- **Preview behaviour:**
  - *GIF previews above play inline; click any preview for the full MP4.*
  - *(Previews display once the GIF files are uploaded to the repo.)*
- **Side view:**
  - The side view shows inversion gate-rejected throughout, because
    side must never report inversion: frontal-plane roll is nearly
    invisible sagittally.
  - What remains visible/reportable from the side is gait timing,
    dorsiflexion/plantarflexion, and heel/ankle gross motion / step
    rhythm.

### 8.3 📊 Synthetic results table &amp; downloads

![Synthetic view validation](figures/synthetic_views.svg)

| Camera view | Azimuth from rear | Coverage | Median shoe width (px) | Bias (°) | MAE (°) | MAE with azimuth correction (°) |
|---|---|---|---|---|---|---|
| rear | 0° | 100.0% | 58.3 | 0.24 | 2.11 | 2.11 |
| rear-oblique-right | 45° | 100.0% | 49.7 | 1.12 | 5.5 | 3.89 |
| side-right | 90° | 0.0% | 16.4 | — | — | — |
| front-oblique-right | 135° | 100.0% | 48.9 | 2.56 | 13.06 | 9.45 |
| front | 180° | 100.0% | 92.5 | -0.12 | 1.68 | 1.68 |

- **Download:**
  - [synthetic_views.csv](data/synthetic_views.csv)
  - [synthetic_views_timeseries.csv](data/synthetic_views_timeseries.csv)
    - Per-frame truth, recovered angle and heel/ankle motion per view.

#### Reading the results

- **Rear:**
  - MAE 2.11° — recovers the known angle best (with front).
- **Front:**
  - MAE 1.68° — recovers the known angle best (with rear).
- **Rear-oblique:**
  - Improves from 5.50° to 3.89° with azimuth correction.
- **Front-oblique:**
  - Stays poor even corrected (13.06° → 9.45°).
- **Side:**
  - Reports no inversion number, and must never report inversion,
    because frontal-plane roll is nearly invisible from the side.
  - 0% inversion coverage — the quality gate rejects inversion on
    every stride rather than inventing a value.
  - Instead, side reports gait timing (initial-contact and toe-off
    estimates), dorsiflexion/plantarflexion, and heel/ankle gross
    motion / step rhythm.

### 8.4 📈 Synthetic motion graphs (like the real-data report)

#### Angle over time vs known ground truth, per view

![Synthetic angle time series](figures/synthetic_views_angle_timeseries.svg)

#### Gross gait motion — heel/ankle trajectories, per view

![Synthetic gross motion](figures/synthetic_views_gross_motion.svg)

#### Honest scope

- **What this validates:**
  - Synthetic validation of geometry and view sensitivity only.
- **What this does not validate:**
  - It does **not** validate pose models against real anatomy.
  - None of the three pose models (RTMPose, MediaPipe or
    RTMW3D) is run here, so nothing in this section ranks or
    clears any of them; their results are in §1–§6.
- **By view:**
  - **Rear and front (frontal-plane) views:**
    - Recover the known angle best.
  - **Oblique views:**
    - Carry perspective/foreshortening error.
    - A simple azimuth correction only partly removes that error.
  - **Side view:**
    - Fails the shoe-width/quality gate for inversion.
    - Roll is nearly invisible sagittally, so **side must never
      report inversion** and no inversion angle is reported from it.
    - This does not mean side view reports nothing at all: it
      reports gait timing, dorsiflexion/plantarflexion, and
      heel/ankle gross motion / step rhythm instead.
- **What is still needed:**
  - Each view still needs validation against the laboratory reference with real data.
  - This table is the synthetic baseline to replace/improve view by view as real data arrives.

<details>
<summary><strong>Regenerate the synthetic section (long detail)</strong></summary>

<br>

`python scripts/make_synthetic_views.py`

</details>
<!-- synthetic-views:end -->
