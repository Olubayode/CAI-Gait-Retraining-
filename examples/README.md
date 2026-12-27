# Examples

Run the synthetic demo from the repository root:

```bash
pip install -e .
cai-gait demo --output-dir demo_output
```

This writes `report.json`, `strides.csv` and `manifest.json` from synthetic
data only. No participant data is included in this repository.

## Sample lab clips

`lab_video1_walking_88-108s.mp4` is a 20 s trimmed/compressed clip
(1280x720, original frame rate) from
public test-run application-setup footage of the laboratory treadmill
setup, previously posted publicly (LinkedIn). It shows **rear-view**
(posterior) treadmill walking with reflective marker clusters and are provided so the
pose adapters can be run without the full-length video (30 MB).
Participant MotionMonitor data/exports are never included in this
repository.

```bash
pip install -e ".[pose]"
python scripts/run_pose_test.py --adapter rtmpose_wholebody \
    --video examples/lab_video1_walking_88-108s.mp4 --label video1 \
    --crop 170,0,500,460 --person-box 50,10,260,430 --out outputs/video1
```

## Video library

### Real lab videos (both rear view)

| Video | Original clip | RTMPose side-by-side | MediaPipe side-by-side |
|---|---|---|---|
| **Video 1** — rear view, 20 s lab bout (across the room) | [![Video 1 original clip preview](lab_video1_walking_88-108s.gif)](lab_video1_walking_88-108s.mp4)<br>[▶ MP4](lab_video1_walking_88-108s.mp4) | [▶ MP4](video1_rtmpose_side_by_side.mp4) · [GIF](video1_rtmpose_side_by_side.gif) | [▶ MP4](video1_mediapipe_side_by_side.mp4) · [GIF](video1_mediapipe_side_by_side.gif) |
| **Video 2** — rear view, short ~2.5 s clip (behind the treadmill) | [![Video 2 original clip preview](video2_rear_short_clip.gif)](video2_rear_short_clip.mp4)<br>[▶ MP4](video2_rear_short_clip.mp4) | [▶ MP4](video2_rtmpose_side_by_side.mp4) · [GIF](video2_rtmpose_side_by_side.gif) | [▶ MP4](video2_mediapipe_side_by_side.mp4) · [GIF](video2_mediapipe_side_by_side.gif) |

- **Video 1** — rear view, 20 s lab bout filmed across the room.
  GIFs are 8 s real-time loops of the 20 s bout.
- **Video 2** — rear view, short ~2.5 s clip from behind the
  treadmill (74 frames, cropped to the participant); only ~2-3
  initial contacts per side, so angle summaries are illustrative only.

Each side-by-side is original walking (🔵 blue label) | model overlay
(🟣 purple label) | live frontal-plane angle graph with moving
cursor. All MP4s are H.264/yuv420p so they play on phones — earlier
overlay clips used MPEG-4 Part 2 (`mp4v`), which iOS displays as a
static poster frame. Regenerate with
`python scripts/make_side_by_side.py`.

### Synthetic camera-position videos (known ground truth)

| Camera position | Preview (GIF — click for MP4) | Synthetic result |
|---|---|---|
| **Rear** | [![Rear synthetic preview](synthetic_rear_side_by_side.gif)](synthetic_rear_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_rear_side_by_side.mp4) | MAE 2.11° — measurement position |
| **Front** | [![Front synthetic preview](synthetic_front_side_by_side.gif)](synthetic_front_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_front_side_by_side.mp4) | MAE 1.68° — measurement position |
| **Rear-oblique (right)** | [![Rear-oblique (right) synthetic preview](synthetic_rear-oblique-right_side_by_side.gif)](synthetic_rear-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_rear-oblique-right_side_by_side.mp4) | MAE 5.50° → 3.89° corrected — usable with correction |
| **Front-oblique (right)** | [![Front-oblique (right) synthetic preview](synthetic_front-oblique-right_side_by_side.gif)](synthetic_front-oblique-right_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_front-oblique-right_side_by_side.mp4) | MAE 13.06° → 9.45° corrected — needs care |
| **Side (right)** | [![Side (right) synthetic preview](synthetic_side-right_side_by_side.gif)](synthetic_side-right_side_by_side.mp4)<br>[▶ Watch MP4](synthetic_side-right_side_by_side.mp4) | 0% coverage, gate-rejected — timing/dorsiflexion only, never inversion |

- [synthetic_closer_rear.mp4](synthetic_closer_rear.mp4) — rendered
  synthetic closer rear-view walker (portrait 1080×1920, shoe
  ~102.5 px, known inversion truth) used for the RTMPose/MediaPipe
  closer-view model test on the results page. Mannequin footage —
  detection test only, not accuracy evidence.

Each synthetic side-by-side shows original synthetic walking | landmark/segment overlay | live graph of recovered angle vs known ground truth. Plain synthetic view clips are also available for [front](synthetic_front_view.mp4) and [side](synthetic_side-right_view.mp4). *GIF previews above play inline; click any preview for the full MP4. (Previews display once the GIF files are uploaded to the repo.)*

Synthetic walker with known inversion (-4..+12°) from each phone
position; clearly labelled synthetic — not participant footage. See
the synthetic multi-position validation table in
`../results/README.md`. Regenerate with
`python scripts/make_synthetic_views.py` (or `--side-by-side-only` to
rebuild just the composites from the existing view clips).
