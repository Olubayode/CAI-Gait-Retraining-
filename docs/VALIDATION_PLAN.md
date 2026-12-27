# Validation Plan

> **Summary:** One laboratory session tests three phone-based approaches
> on the same strides, against the laboratory reference.
>
> - **Approaches:** A (2D), B (monocular 3D), and C (calibrated multi-view).
> - **Reference:** Vicon + Bertec + MotionMonitor.
> - **Decision:** the approach is selected on measurement criteria,
>   not on generic pose-estimation accuracy.

> **Status — read this first**
>
> - **No validation results exist yet.**
> - Everything numeric in this document is a **proposed** engineering gate
>   or a labelled hypothetical.
> - Nothing numeric here is a published clinical standard.
> - Nothing numeric here is a measured result.

---

## Research design

**One laboratory session:**

- Two synchronized smartphones.
- Three analyses of the same strides.

| Approach | Capture | Analysis |
|---|---|---|
| A | 1 camera | Conventional 2D pose (RTMPose WholeBody) |
| B | 1 camera | Monocular 3D pose (RTMW3D candidate, verify first) |
| C | 2 cameras | Calibrated multi-view reconstruction |
| Reference | 11-camera Vicon + Bertec + MotionMonitor | Marker-based whole-shoe-relative-to-shank angle; force-defined initial contact |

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
> — not generic pose-estimation accuracy.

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
- **A 2D estimate of:** 5.4° (error 2.8°)
- **A 3D estimate of:** 7.8° (error 0.4°)
- **Then:** that pattern would favour 3D.
- **But:** whether that happens is exactly what the study tests.

</details>

---

## Protocol anchors

### Population

- **Condition:** chronic ankle instability.
- **Criteria:** International Ankle Consortium criteria.

### Walking protocol

- **Surface:** treadmill walking.
- **Speed:** 1.34 m/s.
- **Familiarization:** included.
- **Capture:** continuous.
- **Strides:** multiple strides analysed.
- **Speed matched strictly, because:**
  - Inversion increases with speed in this population.

### Shoe and markers

- **Shoe:** standardized lab shoe.
- **Marker cluster:** single anterior shoe marker cluster.
- **Segment model:** shoe as one rigid segment.
- **Pressure insole:** a separate stream.

### Convention

- **Force threshold:** provisionally 20 N (configurable).
- **Sign:** inversion positive, provisionally.
- **Alignment:** convention aligned with the laboratory configuration
  before formal validation.
  - Alignment uses a complete export package.

### Robustness check

**Required before clinic claims:**

- A marker-free / clinic-attire robustness check.

**Why:**

- Marker straps will not be present in ordinary clinic use.
- The standardized shoe will not be present in ordinary clinic use.
- The model must not depend on either.

### Scope limits

- **Walking first.**
- Each of these requires separate validation
  and a separate release decision:
  - Running
  - Overground / home use
  - Live cueing

---

## Release gates

> **Outputs remain research-only** until all of these pass:
>
> - Agreement gates
> - Repeatability gates
> - Coverage gates
> - Quality gates

**Each of these requires separate evidence and governance:**

- Live feedback
- Autonomous cue selection
- Clinical claims
