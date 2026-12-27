# Roadmap

## Phase 1 — Offline prototype (current)
- [x] Package scaffold, convention configuration, landmark schema
- [x] Geometry (2D projected + 3D relative rotation), gait events,
      quality gating, MDC comparison, run manifests
- [x] Synthetic demo and unit tests; CI
- [ ] Video ingest probing (real frame timestamps) integration
- [x] RTMPose WholeBody adapter (Approach A) and MediaPipe baseline
- [x] Skeleton/landmark overlay for visual verification
- [x] Verify RTMW3D availability/licence/foot landmarks (exists, Apache-2.0,
      133 keypoints incl. feet; integration still pending)

## Phase 2 — Laboratory alignment
- [ ] Confirm measurement convention with the laboratory configuration
- [ ] Build laboratory export parser from a complete example export package
      (participant data stays out of this public repository)
- [ ] Synchronization procedure test (simultaneous start + sync event +
      force cross-check)
- [ ] Pilot posterior vs rear-oblique phone geometry; freeze placement

## Phase 3 — Paired validation
- [ ] Two-smartphone capture against Vicon/Bertec/MotionMonitor, same strides
- [ ] Score Approaches A/B/C on accuracy, timing, repeatability, change
      detection, coverage, speed
- [ ] Pre-register and apply error gates; select minimum trustworthy
      hardware configuration
- [ ] Marker-free / clinic-attire robustness check

## Phase 4 — Clinician workflow pilot
- [ ] Baseline → cue → compare workflow with clinician supervision
- [ ] Individualized targets from baseline + MDC; indeterminate handling
- [ ] Usability and safety review

## Phase 5 — Live feedback (separate release decision)
- [ ] Real-time pipeline within validated accuracy/coverage limits
- [ ] Automated feedback only after Phase 3–4 evidence and governance

Future directions after CAI walking: other gait conditions, running
(separate validation), enhanced multi-camera configuration, optional
external camera accessory.
