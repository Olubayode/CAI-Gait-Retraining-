# Technology Architecture

## Design principles

1. **One downstream pipeline.** Every capture approach emits the same
   landmark schema, so biomechanics, assessment and retraining logic never
   change when the camera configuration does.
2. **Convention as configuration.** Sign, calibration offset, rotation
   sequence and force threshold are versioned settings. Raw/unconverted
   angles are preserved so outputs can be re-derived after alignment with
   the laboratory configuration without re-running tracking.
3. **Honest uncertainty.** Quality gating excludes unusable strides with
   recorded reasons; comparisons inside the noise band are reported as
   within-noise/indeterminate, never as success or failure.
4. **Offline first.** Recorded-video analysis and laboratory validation
   precede any live feedback.
5. **Markerless by design.** The model estimates anatomical landmarks, not
   laboratory reflective markers, and must be tested in marker-free,
   clinic-like attire before any clinic claim.

## System flow

![System architecture flowchart](figures/architecture_flowchart.svg)

![Supported camera positions](figures/camera_positions.svg)


```mermaid
flowchart LR
    CAP["Capture<br/>phone video, 1080p/60fps starting point,<br/>fixed tripod, flexible camera position"] --> ING["Ingest<br/>preserve real frame timestamps,<br/>flag dropped frames"]
    ING --> POSE["Pose adapter<br/>A 2D / B monocular 3D /<br/>C triangulation / MediaPipe"]
    POSE --> LM["Landmarks<br/>knee, ankle, heel,<br/>big toe, small toe"]
    LM --> QC["Quality control<br/>confidence, visibility,<br/>frame gaps, coverage"]
    QC --> BIO["Biomechanical engine<br/>initial contact, strides,<br/>shoe-relative-to-shank angle"]
    BIO --> ASSESS["Personalized assessment<br/>baseline vs cue, MDC band"]
    ASSESS --> REPORT["Report + run manifest<br/>research-only"]
```

## Components

### Capture and ingest
- Camera position is flexible by design: rear (posterior), rear-oblique,
  front, front-oblique and side (sagittal) positions on either side are
  supported. Posterior is primary **for lab validation** because the
  participant faces the projection screen — a phone behind the treadmill
  sees the shank/shoe frontal plane with no face captured and no screen
  occlusion; rear-oblique is the pilot comparison (less far-foot
  occlusion). Front/front-oblique also see the frontal plane but capture
  the face (privacy) and are occluded by the screen in the lab. Side
  (sagittal) views suit gait timing and dorsiflexion/plantarflexion but
  are weak for inversion roll, which is nearly invisible from the side.
  No view is assumed equally accurate: each position requires its own
  validation against the laboratory reference, and the active view is
  recorded in the run manifest. Exact height/distance are pilot-selected
  per view.

  **Practical takeaway for the lab (synthetic multi-position testing,
  known truth -4..+12° at initial contact, 1.5 px landmark noise):
  rear and front are the measurement positions (MAE 2.11° / 1.68°);
  rear-oblique is usable with azimuth correction (5.50° -> 3.89°);
  front-oblique needs care (13.06° -> 9.45° corrected, perspective
  error remains large); side is for timing/dorsiflexion only — never
  inversion (0% coverage, gate rejects all strides).** Synthetic
  geometry/view-sensitivity baseline only; replace view by view with
  real per-position validation. Per-view motion graphs and CSVs:
  `results/README.md`.
- **Camera count and leg assignment** (`src/cai_gait/cameras.py`):
  with a **single camera** the user selects only the position and
  that camera tracks **both legs** — no right/left camera question is
  ever asked. With **multiple cameras** the user assigns which camera
  focuses on the right leg and which on the left leg, each position
  selectable independently (defaults: rear-oblique on each leg's own
  side). The resolved `camera_setup` (count, per-camera view + focus
  leg, leg assignment) and `this_camera` are recorded in the run
  stats/manifest. Multi-camera setups must cover both legs; a single
  camera must focus on both.
- 1080p at 60 fps is the starting point; main lens, fixed tripod.
- Ingest preserves real per-frame timestamps and flags dropped frames;
  timestamps are never synthesized from nominal fps.
- Synchronization with the laboratory system: start phone recording when
  laboratory recording starts, include a brief visible sync event before
  walking, then measure/correct the exact offset and cross-check foot
  strikes against force data.

### Pose adapters (`adapters.py`)
- **A — RTMPose WholeBody (2D comparator), implemented:** rtmlib +
  ONNX Runtime (balanced mode: RTMW-dw-x-l WholeBody, 256x192; YOLOX
  detector skipped when a fixed person box is supplied). WholeBody
  keypoints include heel/big toe/small toe, unlike standard 17-keypoint
  models. Optional extra `.[pose]`; weights auto-download to the rtmlib
  cache and are never committed.
- **B — Monocular 3D (RTMW3D candidate):** main development candidate.
  Checked 2026-12-27: RTMW3D exists in OpenMMLab MMPose
  (`projects/rtmpose3d`, Apache-2.0), L/X weights trained on Cocktail14,
  133 keypoints including the six foot points, root-relative 3D output
  (z in metres). The official route needs the mmpose/mmcv stack;
  community ONNX exports exist but are unofficial. Foot-landmark accuracy
  for shoe orientation is unvalidated. Depth is inferred, not measured.
  Integration remains a stub.
- **C — Calibrated triangulation:** two synchronized cameras; wider
  separation generally improves depth sensitivity (illustrative geometry:
  30 cm separation at 2.0 m subtends only ~8.6° between viewing rays).
  Adjustable separation is preferred over a narrow fixed stereo bar.
- **MediaPipe Pose, implemented:** Pose Landmarker (Tasks API, heavy
  model bundle). MediaPipe has heel + one foot-index landmark but no
  big/small-toe separation, so `small_toe` is derived, flagged
  not-visible, and quality gating rejects MediaPipe transverse foot
  lines for angle measurement. It remains a detection/timing baseline,
  not an angle source.
- **First lab-video test (2026-12-27):** 20 s walking segments from two
  public test-run lab videos, cropped to the participant, every 2nd
  frame (300 frames each). Both models detected the participant in 100%
  of sampled frames. RTMPose foot confidence averaged 0.73-0.81 and
  quality coverage was 97-100%, but median shoe width was only 5-12 px
  (across-the-room camera), so the angle proxy SD was 8-18° and
  right-foot initial-contact medians were implausibly large (+40-47°):
  a few pixels of vertical toe offset over a ~7 px transverse line.
  Conclusion: these videos verify detection/overlay plumbing, not angle
  accuracy; a closer phone view (shoe ≳100 px wide) is required.
  Synthetic recovery (`synthetic.py`) quantifies this: 1 px landmark
  noise => ~4.1° MAE at 16 px shoe width, ~2.2° at 30 px, ~0.6° at
  120 px; exact recovery at zero noise.
- Product configurations: A single smartphone; B phone plus external
  stereo attachment; C distributed multi-camera. Standard vision is one
  smartphone for accessible assessment; enhanced vision adds cameras for
  precision. Existing depth-camera hardware (e.g. OAK-D, RealSense, ZED
  class devices) is a reference example only, not plug-and-play.

### Geometry (`geometry.py`)
- 2D projected frontal-plane angle: foot transverse line (lateral→medial)
  tilt minus shank tilt from vertical; inversion positive internally.
  Anatomical medial/lateral labelling makes left/right mirroring correct.
  This is a projected proxy: heel/toe points do not define a complete
  anatomical foot frame, and knee/ankle do not define full 3D shank
  orientation. A 5° inversion difference is visually small, so perspective,
  footwear, blur and landmark error are first-order threats.
- 3D relative rotation: orthonormal segment frames,
  `R_shank^T @ R_shoe`, decomposed with a configurable Euler sequence.
  Axis definitions must match the laboratory model; mismatched axes leak
  rotation between dorsiflexion, inversion and internal rotation, which
  cannot be fixed by a sign flip or constant offset.

### Gait events (`events.py`)
- Reference: vertical-force threshold crossing (provisionally 20 N,
  configurable) with interpolation and refractory period.
- Phone-only: kinematic proxy (heel-height minima baseline), to be
  validated against force events with timing error reported.

### Quality and assessment (`quality.py`, `comparison.py`)
- Per-frame gating on landmark visibility/confidence and frame gaps;
  coverage (fraction of usable strides) is a required metric.
- Baseline vs cue: mean angle at initial contact, difference judged
  against an MDC95 noise band from repeatability data (stride-variability
  estimate is a placeholder until test–retest data exist).
- Secondary metric candidate: mean frontal-plane angle over the first 10%
  of stance, potentially more robust to small event-timing errors.

### Data and reproducibility
- Run manifest records convention (with hash), adapter, inputs, outputs,
  package/Python versions, and research-only status.
- Laboratory export package needed for alignment: marker trajectories,
  static calibration trial, calculated angle waveform, force data and event
  labels, timestamps/sampling rates, and model/segment configuration.
  A final-angle-only export cannot support axis realignment.
- **Participant MotionMonitor data/exports are never committed to this
  public repository.** Lab setup descriptions/photos may be public;
  participant data may not. `.gitignore` excludes data directories and
  video/motion-capture formats.

## Software stack

Python (standard-library core), NumPy/SciPy for analysis as needed,
optional pose extras behind adapters, GitHub Actions CI running the test
suite and synthetic demo on Python 3.10–3.12.
