# Validation Plan

> 🧾 See also: [Research strategy](RESEARCH_STRATEGY.md) — why paired
> validity is the current limiting factor and how this plan maps to
> Aim 1 of the three-aim dissertation architecture ·
> [Build log 26–27 Dec 2026](BUILD_LOG_2026-12-27.md) — everything
> built, key results, milestones, and next questions in sequence.

> **Summary:** One laboratory session tests three phone-based approaches
> on the same strides, against the laboratory reference.
>
> - **Approaches:** A (RTMPose WholeBody, 2D), B (RTMW3D,
>   monocular 3D, wired offline via rtmlib community ONNX), and
>   C (calibrated multi-view, still a stub), with MediaPipe Pose
>   as the detection / timing baseline.
> - **Reference:** Vicon + Bertec + MotionMonitor.
> - **Decision:** the approach is selected on measurement criteria,
>   not on generic pose-estimation accuracy.

> **Status — read this first**
>
> - **No paired validation results exist yet** — nothing here has
>   been compared against Vicon/Bertec/MotionMonitor on the same
>   strides.
> - The proposed engineering gates and the labelled hypothetical
>   below are not measured results and are not published clinical
>   standards.
> - The one set of measured numbers in this document is the
>   preliminary Video 1 / Video 2 detection-and-plumbing test of
>   MediaPipe Pose, RTMPose WholeBody, and RTMW3D. Those numbers
>   describe detection, coverage, shoe width, and unvalidated
>   angle proxies at lab distance — not accuracy.

---

## Research design

**One laboratory session:**

- Two synchronized smartphones.
- Three analyses of the same strides.

| Approach | Capture | Analysis |
|---|---|---|
| A | 1 camera | Conventional 2D pose (RTMPose WholeBody, wired offline) |
| B | 1 camera | RTMW3D monocular 3D (wired offline via rtmlib community ONNX; first Video 1 and Video 2 runs done, 3D angle very noisy at lab distance, accuracy unvalidated) |
| C | 2 cameras | Calibrated multi-view reconstruction (stub — not integrated yet) |
| Baseline | 1 camera | MediaPipe Pose (detection / timing baseline, not an angle source) |
| Reference | 11-camera Vicon + Bertec + MotionMonitor | Marker-based whole-shoe-relative-to-shank angle; force-defined initial contact |

**Preliminary plumbing test already done (not validation):**
MediaPipe Pose, RTMPose WholeBody, and RTMW3D were each run
offline on Video 1 (20 s rear-view segment, 300 sampled frames)
and Video 2 (about 2.5 s rear-view clip, 74 frames). All three
models detected the participant in 100% of sampled frames in
both videos. RTMW3D — wired offline via rtmlib community ONNX
(~369 MB, CPU; run with `--adapter rtmw3d`) — gave, left / right:

| Video | Detection | Quality coverage | Median shoe width | 2D initial-contact median | Exploratory 3D initial-contact median | 3D angle SD |
|---|---|---|---|---|---|---|
| **Video 1** (300 frames) | 100% | 100% / 97% | 16.4 / 8.2 px | +3.71° / +34.06° | −3.09° / +48.13° | 23.0° / 39.5° |
| **Video 2** (74 frames) | 100% | 100% / 97% | 15.2 / 7.6 px | +0.23° / +30.30° | −14.75° / +40.30° | 30.5° / 40.8° |

In plain language: RTMW3D detection and tracking plumbing works,
but at a median shoe width of only about 8–16 px its exploratory
3D angle was very noisy (SD 23.0–40.8°) and the right-foot
initial-contact medians were implausibly large, exactly as for
RTMPose WholeBody at the same distance. MediaPipe Pose quality
coverage was 0% / 0% by design (derived small toe gated out).
None of this ranks the models: that requires a closer view
(shoe ≳100 px) and paired Vicon/Bertec ground truth on the
same strides, which is what the session below is for. In the
phone web app the selector status matches this: MediaPipe Pose
runs live in the browser, while RTMPose WholeBody and RTMW3D
are offline workflows on recorded video.

**Why record two views, when the product goal is one phone?**

- It preserves the calibrated multi-camera fallback.
- It does so without extra sessions.

---

## Evaluation criteria

**Each approach is scored on:**

1. **Ankle/shoe inversion accuracy at initial contact**
   - Bias
   - MAE
   - RMSE
   - Bland–Altman limits vs reference
2. **Initial-contact detection timing error**
   - In ms / frames, vs the force reference
3. **Repeatability**
   - Test–retest
   - SEM
   - MDC95
4. **Within-person change detection**
   - After a retraining cue
5. **Coverage**
   - Percentage of strides successfully measured
6. **Processing speed**
   - Including real-time potential

> **Model selection uses these criteria**
> — not generic pose-estimation accuracy. It applies to every
> candidate: Approach A (RTMPose WholeBody), Approach B
> (RTMW3D, wired offline via rtmlib community ONNX), Approach C
> (calibrated multi-view, currently a stub), and the MediaPipe
> Pose baseline for detection / timing.

---

## Published comparator: Foot4D vs. Vicon

**What was published:**

- A dedicated markerless system (**Foot4D**) compared with Vicon,
  synchronized on the same strides, in **60 patients with ankle
  injuries** walking on a treadmill (*Sensors*, July 2026).
- Spatiotemporal agreement was good-to-excellent.
- **Ankle frontal-plane agreement was only ICC ≈ 0.807** — the
  lower edge of "good," weaker than the easier measures, and
  exactly the quantity this project must measure.

**How it supports this plan:**

- It confirms the limiting factor is field-wide: frontal-plane
  ankle orientation is where markerless systems are weakest, so
  the closer shot (shoe ≳100 px), rear/front measurement
  positions, quality gating, and paired validation in this plan
  are the right response, rather than extra features first.
- It provides a published benchmark (ICC ≈ 0.807) that this
  project's paired validation will be read against.

**How it does not transfer:**

- 0.807 is **Foot4D's number, not this project's result**. It was
  not calculated from Video 1, Video 2, or synthetic data, and
  different hardware, model, distance, angle definition, and
  population mean it cannot validate a one-phone CAI system.
- It also does not answer this project's distinct questions:
  minimum trustworthy phone configuration, CAI-specific
  baseline-versus-cued change detection against MDC95, and
  clinic-workflow feasibility.

| System | Population / reference | Ankle frontal-plane ICC | Bias / MAE | MDC95 |
|---|---|---|---|---|
| **Foot4D (published, *Sensors* July 2026)** | 60 ankle-injury patients, paired Vicon | **≈ 0.807** | as reported in the paper | — |
| **This phone system** | CAI, paired Vicon/Bertec/MotionMonitor strides | **pending validation** | **pending validation** | **pending validation** |

**Agreement reporting, ready in code:**

- `cai_gait.agreement.agreement_report(phone_angles,
  reference_angles)` returns ICC(2,1) absolute agreement with
  95% confidence interval, bias, MAE, RMSE, Bland–Altman limits
  of agreement, SEM, MDC95, and n/coverage, per model, camera
  position, and leg/session.
- The calculations are unit-tested now on synthetic paired data
  with known answers (perfect agreement ICC = 1, constant bias,
  added noise).
- **Pending-state handling:** with no, empty, or insufficient
  paired data the function returns `pending_validation` with no
  statistics and no error, so the prototype pipeline is
  unaffected before Vicon data exist.
- When paired data arrive, one contained step remains: a parser
  for the laboratory's exact export format, written from one
  complete example export rather than guessed. Synchronization
  (visible sync event) and angle-definition alignment (segment,
  sign, static calibration) must be settled first, so the
  statistics compare the same strides and the same construct.
- **What we will not claim:** no accuracy, agreement, or
  clinical claim before paired validation in CAI, and ICC is
  never reported alone — bias/MAE/limits/MDC95 in degrees always
  accompany it, because the clinical question is whether one
  person's change is real.

---

## Proposed gates

**Status of these gates:**

- Prospective.
- To be pre-registered.
- Illustrative starting points for discussion.
- To be locked before data collection.

| Gate | Proposed starting point |
|---|---|
| **MAE — research report** | ≤ 3° |
| **MAE — supervised-feedback candidate** | ≤ 2° |
| **Event timing** | Within about one frame |
| **Bias** | Pre-specified threshold |
| **Limits of agreement** | Pre-specified threshold |
| **MDC** | Pre-specified threshold |
| **Coverage** | Pre-specified threshold |

**What these gates are not:**

- Group differences from published trials are **not**
  individual target ranges.
- Intervention effects from published trials are **not**
  pass/fail thresholds.

<details>
<summary><strong>Hypothetical illustration only (not results)</strong></summary>

- **If the reference read:** 8.2°
- **An RTMPose WholeBody 2D estimate (Approach A) of:** 5.4° (error 2.8°)
- **An RTMW3D monocular 3D estimate (Approach B) of:** 7.8° (error 0.4°)
- **Then:** that pattern would favour RTMW3D monocular 3D.
- **But:** whether that happens is exactly what the study tests.

</details>

---

## Protocol anchors

### Population

- **Condition:** chronic ankle instability (CAI).
- **Criteria:** International Ankle Consortium (IAC) criteria,
  including at least one significant lateral ankle sprain at least
  12 months before enrolment, the most recent sprain more than
  3 months before enrolment, a history of giving way / recurrent
  sprain / perceived instability (including at least two giving-way
  episodes in the previous six months in the IAC wording), and
  questionnaire criteria such as CAIT < 24.
- **Patient-reported outcomes discussed:** FAAM-ADL and FAAM-Sport,
  recorded alongside — never as a substitute for — the measured
  gait quantities.

### Walking protocol

- **Surface:** treadmill walking, clinician-supervised; this is an
  assessment aid, not autonomous diagnosis or treatment.
- **Speed:** standardized 1.34 m/s for the reference protocol.
- **Familiarization:** 5 minutes before capture.
- **Capture:** 1 minute of continuous gait data.
- **Strides:** 10 consecutive strides analysed per condition in the
  reference protocol.
- **Speed matched strictly, because** inversion at initial contact
  increases with walking speed in this population, so comparing a
  baseline bout and a cued bout at different speeds could create or
  hide an apparent change that is really a speed effect.
- **Published effects are not targets:** the published group
  differences and the 7.3° biofeedback-trial reduction in inversion
  at initial contact are group-level research findings; they are not
  individual target ranges and not pass/fail thresholds for one
  patient, whose change is judged against their own baseline and the
  measurement-noise (MDC) band.

### Shoe and markers

- **Shoe:** standardized, laboratory-provided shoe — confirmed
  current practice, not the participant's own shoe.
- **Marker cluster:** a single anterior shoe-mounted cluster close
  to the ankle, with no separate rearfoot cluster and no separate
  forefoot cluster; the shank cluster is on the lateral shin, the
  thigh cluster at the back of the thigh, and the pelvis/sacrum
  cluster at the center of the back.
- **Segment model:** the shoe is tracked as one rigid segment, so
  the operational laboratory reference is the whole-shoe segment
  relative to the shank; this must be kept distinct from the
  published rearfoot-relative-to-shank construct and from the phone
  proxy until MotionMonitor naming/calibration is aligned.
- **Pressure insole:** a Moticon pressure insole inside the shoe,
  which is a separate tracker/data stream from the external Vicon
  markers.

### Convention

- **Force threshold:** 20 N vertical-force threshold is the current
  adjustable working value for Bertec initial contact; it is
  configurable in code and is not frozen as a permanent
  clinical/product specification.
- **Sign:** inversion positive and eversion negative, provisionally;
  the angle is whole shoe relative to shank, calibrated from a
  static standing reference, in degrees, with a configurable
  rotation sequence.
- **Alignment:** the convention is aligned with the laboratory
  configuration before formal validation, using a complete export
  package (marker trajectories, static calibration trial, calculated
  angle waveform, Bertec force data and event labels, timestamps and
  sampling rates, and ideally the model/segment definition or a
  MotionMonitor configuration screenshot).
- **Why the complete package matters:** an export containing only the
  final angle column shows what MotionMonitor reported but not how
  it calculated it, so it cannot support axis realignment; with raw
  marker trajectories the angle can be recomputed under assumed axes
  and adjusted until it matches MotionMonitor, revealing the exact
  convention.
- **Not a development blocker:** because the convention is
  configurable and raw/unconverted outputs are preserved, alignment
  confirmation is required before formal validation, not before
  building the offline prototype.

### Camera-position rules

- **Measurement positions:** rear and front see the frontal plane in
  which inversion lives; rear is primary in the laboratory because
  the participant faces the projection screen, so a phone behind the
  treadmill sees the shank/shoe frontal plane without capturing the
  face or being occluded by the screen.
- **Oblique positions:** rear-oblique is usable with correction and
  may reduce far-foot occlusion; front-oblique needs care because
  perspective/foreshortening error remains large even after azimuth
  correction.
- **Side position — absolute rule:** a side/sagittal camera must
  never report inversion, because frontal-plane roll is nearly
  invisible from the side; the quality gate rejects inversion and
  reports no inversion number. Side view instead reports gait timing
  (initial-contact and toe-off estimates), dorsiflexion/
  plantarflexion, and heel/ankle gross motion / step rhythm.
- **Per-view validation:** “supported by design” means the pipeline
  accepts and records a position; it does not mean that position is
  equally accurate, and every view requires separate validation
  before angle claims are made from it.
- **Record more views than the product needs:** during validation,
  record two (or, if occlusion requires it, three) synchronized phone
  views in the same session, even though the product goal is one
  phone, so the calibrated multi-camera fallback is preserved without
  extra sessions.

### Robustness check

**Required before clinic claims:**

- A marker-free / clinic-attire robustness check.

**Why:**

- Marker straps and white wraps will not be present in ordinary
  clinic use, and neither will the standardized laboratory shoe.
- No model — MediaPipe Pose, RTMPose WholeBody, or RTMW3D — must
  secretly learn the white straps or reflective markers in
  laboratory videos, because it could then look accurate in
  validation and fail in the clinic. RTMW3D in particular is
  currently only tested at lab distance, where its 3D angle was
  very noisy, so its closer-range, marker-free behaviour is
  entirely unproven.
- Laboratory appearance also differs in other ways — for example a
  black shoe against a black treadmill belt gives low visual
  contrast for heel/toe tracking — so robustness must be demonstrated
  in marker-free, clinic-like attire and ordinary footwear before
  any clinic claim.

### Scope limits

- **Walking first.**
- Each of these requires separate validation
  and a separate release decision:
  - Running
  - Overground / home use
  - Live cueing

---

## Release gates

> **Outputs remain research-only** — including the RTMW3D
> exploratory 3D angle, which was very noisy in Video 1 and
> Video 2 — until all of these pass:
>
> - Agreement gates
> - Repeatability gates
> - Coverage gates
> - Quality gates

**Each of these requires separate evidence and governance:**

- Live feedback
- Autonomous cue selection
- Clinical claims
