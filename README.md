# CAI Gait Retraining

Markerless smartphone gait assessment and retraining research prototype for
people with chronic ankle instability (CAI).

> **Research only.** This software is an offline research prototype. Its
> outputs are not clinical measurements and must not be used for diagnosis,
> treatment decisions, or unsupervised training until validated against a
> laboratory reference standard (Vicon / Bertec / MotionMonitor) on the same
> strides and released through an appropriate clinical governance process.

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
primary phone view; rear-oblique is the pilot comparison.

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

## Repository layout

```
configs/    measurement-convention configuration
docs/       architecture, validation plan, roadmap
src/cai_gait/
  convention.py   configurable sign/calibration/sequence/threshold
  landmarks.py    shared landmark schema for all adapters
  geometry.py     2D projected angle + 3D relative rotation
  events.py       force-threshold and kinematic gait events
  quality.py      quality gating, coverage
  comparison.py   baseline vs cue with MDC band
  adapters.py     pose-model interfaces (A / B / C / baseline)
  ingest.py       video metadata + timestamp preservation contract
  manifest.py     reproducible run manifests
  cli.py          command-line interface + synthetic demo
tests/      unit tests (geometry sign/mirroring, events, MDC, quality, manifest)
```

## Status

Offline prototype scaffold. Pose-model integrations are adapter interfaces
with stubs; validation against the laboratory reference has not yet been
performed. Proposed error gates in `docs/VALIDATION_PLAN.md` are prospective
engineering targets, not published clinical standards, and any illustrative
numbers are labelled hypothetical.

## License

Apache-2.0 (see `LICENSE`).
