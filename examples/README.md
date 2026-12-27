# Examples

Run the synthetic demo from the repository root:

```bash
pip install -e .
cai-gait demo --output-dir demo_output
```

This writes `report.json`, `strides.csv` and `manifest.json` from synthetic
data only. No participant data is included in this repository.

## Sample lab clips

`lab_video1_walking_88-108s.mp4` and `lab_video2_walking_308-328s.mp4`
are 20 s trimmed/compressed clips (1280x720, original frame rate) from
public test-run application-setup footage of the laboratory treadmill
setup, previously posted publicly (LinkedIn). They show posterior-view
treadmill walking with reflective marker clusters and are provided so the
pose adapters can be run without the full-length videos (30 MB / 100 MB).
Participant MotionMonitor data/exports are never included in this
repository.

```bash
pip install -e ".[pose]"
python scripts/run_pose_test.py --adapter rtmpose_wholebody \
    --video examples/lab_video1_walking_88-108s.mp4 --label video1 \
    --crop 170,0,500,460 --person-box 50,10,260,430 --out outputs/video1
```

## Side-by-side and overlay clips

For each model/video: `*_side_by_side.mp4` (original walking | model
overlay | live angle graph with moving cursor), `*_side_by_side.gif`
(animated, used on the homepage and in `results/`), and
`*_overlay_h264.mp4` (overlay only). All clips are H.264/yuv420p so they
play on phones — earlier overlay clips used MPEG-4 Part 2 (`mp4v`),
which iOS displays as a static poster frame. Regenerate with
`python scripts/make_side_by_side.py`.

Synthetic per-position sample videos (`synthetic_<view>_view.mp4/.gif`
for rear, front, rear-oblique-right, front-oblique-right, side-right)
show a synthetic walker with known inversion (-4..+12°) from each phone
position; see the synthetic multi-position validation table in
`../results/README.md`. Clearly labelled synthetic — not participant
footage.

Each synthetic view also has a side-by-side composite
(`synthetic_<view>_side_by_side.mp4/.gif`): original synthetic walking
(blue label) | landmark/segment overlay (purple label) | live angle
graph showing the recovered angle vs the known ground truth with a
moving cursor. The side view shows gate-rejected throughout (no usable
inversion angle from that position). Regenerate with
`python scripts/make_synthetic_views.py` (or `--side-by-side-only` to
rebuild just the composites from the existing view clips).

## Featured real example — new short rear-view clip (~2.5 s)

`newvideo_rear_short_clip.mp4` is the featured real-data example: a
short (~2.5 s, 74-frame) rear-view clip, cropped to the participant,
with `newvideo_rtmpose_side_by_side.mp4/.gif`,
`newvideo_mediapipe_side_by_side.mp4/.gif` and matching
`*_overlay_h264.mp4` clips. It replaces the Video 2 segment as the
featured example (Video 2's 308-328 s segment is mostly
standing/slow and looks static; its clips/data remain as secondary
material). Video 1 is unchanged. Short duration = only ~2-3 initial
contacts per side; angle summaries are illustrative only.
