# Validation Plan

No validation results exist yet. Everything numeric in this document is a
**proposed** engineering gate or a labelled hypothetical — not a published
clinical standard and not a measured result.

## Research design

One laboratory session, two synchronized smartphones, three analyses of the
same strides:

| Approach | Capture | Analysis |
|---|---|---|
| A | 1 camera | Conventional 2D pose (RTMPose WholeBody) |
| B | 1 camera | Monocular 3D pose (RTMW3D candidate, verify first) |
| C | 2 cameras | Calibrated multi-view reconstruction |
| Reference | 11-camera Vicon + Bertec + MotionMonitor | Marker-based whole-shoe-relative-to-shank angle; force-defined initial contact |

Recording two views even though the product goal is one phone preserves the
calibrated multi-camera fallback without extra sessions.

## Evaluation criteria

Each approach is scored on:

1. Ankle/shoe inversion accuracy at initial contact (bias, MAE, RMSE,
   Bland–Altman limits vs reference)
2. Initial-contact detection timing error (ms / frames vs force reference)
3. Repeatability (test–retest, SEM, MDC95)
4. Within-person change detection after a retraining cue
5. Coverage: percentage of strides successfully measured
6. Processing speed / real-time potential

Model selection uses these criteria — not generic pose-estimation accuracy.

## Proposed gates (prospective, to be pre-registered)

Illustrative starting points for discussion, to be locked before data
collection: MAE ≤ 3° for a research report and ≤ 2° for a
supervised-feedback candidate; event timing within about one frame;
pre-specified bias, limits-of-agreement, MDC and coverage thresholds.
Group differences and intervention effects from published trials are **not**
individual target ranges or pass/fail thresholds.

*Hypothetical illustration only (not results): if the reference read 8.2°,
a 2D estimate of 5.4° (error 2.8°) and a 3D estimate of 7.8° (error 0.4°)
would favour 3D — whether that happens is exactly what the study tests.*

## Protocol anchors

- Population: chronic ankle instability, International Ankle Consortium
  criteria.
- Treadmill walking at 1.34 m/s, familiarization, continuous capture,
  multiple strides analysed; speed matched strictly because inversion
  increases with speed in this population.
- Standardized lab shoe, single anterior shoe marker cluster, shoe as one
  rigid segment; pressure insole is a separate stream.
- Force threshold provisionally 20 N (configurable); inversion positive
  provisionally; convention aligned with the laboratory configuration
  before formal validation using a complete export package.
- Marker-free / clinic-attire robustness check required before clinic
  claims: marker straps and the standardized shoe will not be present in
  ordinary clinic use, and the model must not depend on them.
- Walking first; running, overground/home use and live cueing each require
  separate validation and release decisions.

## Release gates

Outputs remain **research-only** until agreement, repeatability, coverage
and quality gates pass. Live feedback, autonomous cue selection and
clinical claims require separate evidence and governance.
