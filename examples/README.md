# Examples

**Summary first:** synthetic demo first, then the real rear-view lab
clips, then the synthetic camera-position videos with known ground
truth. No participant data is included in this repository.

---

## Synthetic demo

### Steps

1. **Run from the repository root**
2. **Install**
3. **Run the demo**

```bash
pip install -e .
cai-gait demo --output-dir demo_output
```

### What it writes

- `report.json`
- `strides.csv`
- `manifest.json`

- **Data:** synthetic data only
- **Participant data:** none included in this repository

---

## Sample lab clips

### `lab_video1_walking_88-108s.mp4`

- **Length:** 20 s trimmed / compressed clip
- **Resolution:** 1280x720
- **Frame rate:** original frame rate
- **Source:** public test-run application-setup footage of the
  laboratory treadmill setup, previously posted publicly (LinkedIn)
- **View:** **rear-view** (posterior) treadmill walking
  - With reflective marker clusters
- **Why it is provided:** so the pose adapters can be run without the
  full-length video (30 MB)
- **Never included in this repository:** participant MotionMonitor
  data/exports

### Run the pose adapter on it

```bash
pip install -e ".[pose]"
python scripts/run_pose_test.py --adapter rtmpose_wholebody \
    --video examples/lab_video1_walking_88-108s.mp4 --label video1 \
    --crop 170,0,500,460 --person-box 50,10,260,430 --out outputs/video1
# RTMW3D monocular 3D (Approach B, offline):
python scripts/run_pose_test.py --adapter rtmw3d \
    --video examples/lab_video1_walking_88-108s.mp4 --label video1 \
    --out outputs/video1_rtmw3d
```

---

## Video library

### Real lab videos (both rear view)

*Stacked and labelled so the library stays readable on a phone.
Each real lab video has side-by-sides for all three models:
RTMPose WholeBody, RTMW3D (monocular 3D) and MediaPipe Pose.*

#### Video 1 — rear view, 20 s lab bout (across the room)

- **Original clip:** [![Video 1 original clip preview](lab_video1_walking_88-108s.gif)](lab_video1_walking_88-108s.mp4)<br>[▶ MP4](lab_video1_walking_88-108s.mp4)
- **RTMPose side-by-side:** [▶ MP4](video1_rtmpose_side_by_side.mp4) · [GIF](video1_rtmpose_side_by_side.gif)
- **RTMW3D side-by-side:** [![Video 1 RTMW3D side by side](video1_rtmw3d_side_by_side.gif)](video1_rtmw3d_side_by_side.mp4)<br>[▶ MP4](video1_rtmw3d_side_by_side.mp4) · [GIF](video1_rtmw3d_side_by_side.gif)
- **MediaPipe side-by-side:** [▶ MP4](video1_mediapipe_side_by_side.mp4) · [GIF](video1_mediapipe_side_by_side.gif)

#### Video 2 — rear view, short ~2.5 s clip (behind the treadmill)

- **Original clip:** [![Video 2 original clip preview](video2_rear_short_clip.gif)](video2_rear_short_clip.mp4)<br>[▶ MP4](video2_rear_short_clip.mp4)
- **RTMPose side-by-side:** [▶ MP4](video2_rtmpose_side_by_side.mp4) · [GIF](video2_rtmpose_side_by_side.gif)
- **RTMW3D side-by-side:** [![Video 2 RTMW3D side by side](video2_rtmw3d_side_by_side.gif)](video2_rtmw3d_side_by_side.mp4)<br>[▶ MP4](video2_rtmw3d_side_by_side.mp4) · [GIF](video2_rtmw3d_side_by_side.gif)
- **MediaPipe side-by-side:** [▶ MP4](video2_mediapipe_side_by_side.mp4) · [GIF](video2_mediapipe_side_by_side.gif)

#### Notes on each video

- **Video 1** — rear view, 20 s lab bout filmed across the room
  - **GIFs:** 8 s real-time loops of the 20 s bout
- **Video 2** — rear view, short ~2.5 s clip from behind the treadmill
  - **Frames:** 74 frames, cropped to the participant
  - **Initial contacts:** only ~2-3 per side
    - So angle summaries are illustrative only
- **RTMW3D side-by-sides** — monocular 3D candidate (Approach B),
  run offline on both videos
  - **Video 1:** quality coverage 100% / 97% (left / right); median
    shoe width 16.4 / 8.2 px; angle at initial contact
    +3.7° / +34.1° (left / right)
  - **Video 2:** quality coverage 100% / 97% (left / right); median
    shoe width 15.2 / 7.6 px; angle at initial contact
    +0.2° / +30.3° (left / right)
  - **Caution:** its exploratory 3D angle is very noisy at lab
    distance (SD 23–41°) and is not yet validated

#### How to read each side-by-side

1. **Original walking** — 🔵 blue label
2. **Model overlay** — 🟣 purple label
3. **Live frontal-plane angle graph** — with moving cursor

#### File format

- **All MP4s:** H.264 / yuv420p, so they play on phones
- **Earlier overlay clips:** used MPEG-4 Part 2 (`mp4v`)
  - Which iOS displays as a static poster frame
- **Regenerate:** `python scripts/make_side_by_side.py`

### Synthetic camera-position videos (known ground truth)

| Camera position | Preview (GIF — click for MP4) | Synthetic result |
|---|---|---|
| **Rear** | [![Rear synthetic preview](synthetic_rear_side_by_side.gif)](synthetic_rear_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_rear_side_by_side.mp4) | MAE 2.11° — measurement position |
| **Front** | [![Front synthetic preview](synthetic_front_side_by_side.gif)](synthetic_front_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_front_side_by_side.mp4) | MAE 1.68° — measurement position |
| **Rear-oblique (right)** | [![Rear-oblique (right) synthetic preview](synthetic_rear-oblique-right_side_by_side.gif)](synthetic_rear-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_rear-oblique-right_side_by_side.mp4) | MAE 5.50° → 3.89° corrected — usable with correction |
| **Front-oblique (right)** | [![Front-oblique (right) synthetic preview](synthetic_front-oblique-right_side_by_side.gif)](synthetic_front-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_front-oblique-right_side_by_side.mp4) | MAE 13.06° → 9.45° corrected — needs care |
| **Side (right)** | [![Side (right) synthetic preview](synthetic_side-right_side_by_side.gif)](synthetic_side-right_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_side-right_side_by_side.mp4) | 0% inversion coverage, gate-rejected — **never reports inversion**; reports timing, dorsiflexion/plantarflexion and gross motion instead |

#### Closer-view synthetic clip

- [synthetic_closer_rear.mp4](synthetic_closer_rear.mp4)
  - **What it is:** rendered synthetic closer rear-view walker
  - **Format:** portrait 1080×1920
  - **Shoe size:** ~102.5 px
  - **Ground truth:** known inversion truth
  - **Used for:** the three-model (RTMPose / MediaPipe / RTMW3D)
    closer-view model test on the results page
  - **RTMW3D side-by-side:** [synthetic_closer_rtmw3d_side_by_side.mp4](synthetic_closer_rtmw3d_side_by_side.mp4)
    (preview GIF alongside); RTMW3D detected 180/180 frames but
    quality coverage was 0% left / 14.4% right and angle MAE
    23.6° / 43.5° vs known truth — mannequin limits apply
  - **Limit:** mannequin footage — detection test only, not accuracy
    evidence

#### How to read each synthetic side-by-side

1. **Original synthetic walking**
2. **Landmark / segment overlay**
3. **Live graph** of recovered angle vs. known ground truth

- **Plain synthetic view clips are also available:**
  - [front](synthetic_front_view.mp4)
  - [side](synthetic_side-right_view.mp4)
- **Previews:** *GIF previews above play inline; click any preview
  for the full MP4. (Previews display once the GIF files are uploaded
  to the repo.)*

#### Side-view rule (read before using the side clips)

- **Side must never report inversion:** frontal-plane shoe roll is
  nearly invisible from a side/sagittal camera, so the quality gate
  rejects inversion on every stride (0% inversion coverage in the
  synthetic test) and no inversion number is reported.
- **What the side clips do show instead:** gait timing
  (initial-contact and toe-off estimates), dorsiflexion/
  plantarflexion, and heel/ankle gross motion / step rhythm, which
  remain visible from the side even when roll is not.
- **Synthetic scope:** these clips validate geometry and
  camera-position sensitivity against known ground truth; they do not
  validate pose models against real anatomy, and every camera
  position still needs real-data validation against the laboratory
  reference.

#### About the synthetic walker

- **Known inversion:** -4..+12°
- **Positions:** from each phone position
- **Labelling:** clearly labelled synthetic — not participant footage
- **Full validation table:** see the synthetic multi-position
  validation table in `../results/README.md`

<details>
<summary>Regenerating the synthetic videos</summary>

- **Regenerate all:** `python scripts/make_synthetic_views.py`
- **Rebuild just the composites** from the existing view clips:
  `--side-by-side-only`

</details>
