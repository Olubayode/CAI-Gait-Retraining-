# Roadmap

> **Summary:** Build the offline prototype first, align it with the
> laboratory, validate it on paired data, pilot the clinician workflow,
> and treat live feedback as a separate release decision.
>
> - **Current phase:** Phase 1 — Offline prototype.
> - **Order matters:** each phase depends on the evidence before it.

---

## Phases at a glance

| Phase | Focus | Status | Checklist |
|---|---|---|---|
| **1** | Offline prototype | Current | 6 of 7 done |
| **2** | Laboratory alignment | — | 0 of 4 done |
| **3** | Paired validation | — | 0 of 4 done |
| **4** | Clinician workflow pilot | — | 0 of 3 done |
| **5** | Live feedback | Separate release decision | 0 of 2 done |

---

## Phase 1 — Offline prototype (current)

**Focus:** a working offline pipeline, before any laboratory claim.

- [x] Package scaffold, convention configuration, landmark schema
- [x] Geometry (2D projected + 3D relative rotation), gait events,
      quality gating, MDC comparison, run manifests
- [x] Synthetic demo and unit tests; CI
- [ ] Video ingest probing (real frame timestamps) integration
- [x] RTMPose WholeBody adapter (Approach A) and MediaPipe baseline
- [x] Skeleton/landmark overlay for visual verification
- [x] Verify RTMW3D availability/licence/foot landmarks (exists, Apache-2.0,
      133 keypoints incl. feet)
- [x] RTMW3D adapter (Approach B) wired via rtmlib ONNX and run on
      Video 1 + Video 2 (100% detection; 3D angle very noisy at lab
      distance, unvalidated — closer-range validation still open)

**Still open in this phase:**

- Video ingest probing (real frame timestamps) integration.

---

## Phase 2 — Laboratory alignment

**Focus:** match the laboratory convention and placement
before formal validation.

- [ ] Confirm measurement convention with the laboratory configuration
- [ ] Build laboratory export parser from a complete example export package
      (participant data stays out of this public repository)
- [ ] Synchronization procedure test (simultaneous start + sync event +
      force cross-check)
- [ ] Pilot posterior vs rear-oblique phone geometry; freeze placement

---

## Phase 3 — Paired validation

**Focus:** score every approach on the same strides,
against the laboratory reference.

- [ ] Two-smartphone capture against Vicon/Bertec/MotionMonitor, same strides
- [ ] Score Approaches A/B/C on accuracy, timing, repeatability, change
      detection, coverage, speed
- [ ] Pre-register and apply error gates; select minimum trustworthy
      hardware configuration
- [ ] Marker-free / clinic-attire robustness check

---

## Phase 4 — Clinician workflow pilot

**Focus:** the supervised baseline-to-cue workflow,
with indeterminate results handled honestly.

- [ ] Baseline → cue → compare workflow with clinician supervision
- [ ] Individualized targets from baseline + MDC; indeterminate handling
- [ ] Usability and safety review

---

## Phase 5 — Live feedback (separate release decision)

**Focus:** real-time feedback only inside the limits
already validated.

- [ ] Real-time pipeline within validated accuracy/coverage limits
- [ ] Automated feedback only after Phase 3–4 evidence and governance

---

## Scope rules that apply to every phase

- **Build order:** offline recorded-video prototype first, then paired
  laboratory validation against Vicon/Bertec/MotionMonitor, then a
  clinician-supervised workflow pilot, and only then live feedback.
- **Research-only until validated:** phone outputs remain research-only
  until paired validation passes agreement, repeatability, coverage
  and quality gates; live cueing, home/overground use, running,
  autonomous cue selection and clinical claims each require separate
  evidence and a separate release decision.
- **Side-camera rule:** a side/sagittal camera must never report
  inversion, because frontal-plane roll is nearly invisible from the
  side; it reports gait timing, dorsiflexion/plantarflexion and
  heel/ankle gross motion instead, with the quality gate rejecting
  inversion rather than inventing a number.
- **Camera-count rule:** with a single camera the user selects only
  the position and that camera tracks both legs, so no right/left
  camera question is asked; leg assignment (which camera focuses on
  the right leg and which on the left) applies only with multiple
  cameras.

## Future directions

**After CAI walking:**

- **Other gait conditions**
- **Running**
  - Separate validation.
- **Enhanced multi-camera configuration**
- **Optional external camera accessory**
