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
