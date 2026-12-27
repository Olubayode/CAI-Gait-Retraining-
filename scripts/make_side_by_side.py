#!/usr/bin/env python3
"""Side-by-side composite videos + README GIFs, and H.264 overlay clips.

For each run (outputs/<run>/landmarks.csv + angles.csv + stats.json) and
its public sample clip, builds a three-panel video:

    original walking (cropped) | model overlay | live angle graph

with a moving time cursor on the graph, encoded as H.264/yuv420p
(plays on iPhone — the earlier overlay clips used MPEG-4 Part 2 `mp4v`,
which iOS shows as a static poster frame). Also writes a small animated
GIF of the composite for the GitHub README, and re-encodes each plain
overlay clip to H.264.

    python scripts/make_side_by_side.py \
        --outputs outputs --clips examples --out examples

Sample clips expected in --clips: lab_video1_walking_88-108s.mp4 and
video2_rear_short_clip.mp4 (Video 2: short rear-view clip,
pre-cropped to the participant). Landmark
timestamps are absolute in the source video; the segment start in each
run's stats.json aligns them to the sample clip.
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from pathlib import Path

SAMPLES = {"video1": ("lab_video1_walking_88-108s.mp4", 88.0),
           # Video 2 = short rear-view clip, sample already cropped to
           # the run crop, so frame crop is the full sample frame and
           # landmarks are offset by the original crop origin.
           "video2": ("video2_rear_short_clip.mp4", 0.0)}
RUNS = ["video1_rtmpose", "video2_rtmpose", "video1_mediapipe",
        "video2_mediapipe"]
COLOURS = {"left": (255, 200, 60), "right": (120, 255, 80)}  # BGR-ish labels


def read_csv(path):
    with open(path, newline="") as fh:
        return list(csv.DictReader(fh))


def ffmpeg_writer(path: Path, width: int, height: int, fps: float):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
           "-pix_fmt", "bgr24", "-s", f"{width}x{height}", "-r", str(fps),
           "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "23", "-movflags", "+faststart", str(path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def draw_landmarks(cv2, img, pts, crop):
    x0, y0 = crop[0], crop[1]
    for side in ("left", "right"):
        colour = COLOURS[side][::-1]
        def pt(part):
            x, y = pts[f"{side}_{part}"]
            return (int(x - x0), int(y - y0))
        for a, b in (("knee", "ankle"), ("ankle", "heel"),
                     ("heel", "big_toe"), ("small_toe", "big_toe")):
            cv2.line(img, pt(a), pt(b), colour, 2)
        for part in ("knee", "ankle", "heel", "big_toe", "small_toe"):
            cv2.circle(img, pt(part), 4, colour, -1)
    return img


def graph_panel(cv2, np, width, height, series, t_now, title):
    panel = np.full((height, width, 3), 255, np.uint8)
    cv2.putText(panel, title, (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.55,
                (30, 30, 30), 1, cv2.LINE_AA)
    cv2.putText(panel, "angle proxy (deg), inversion +", (10, 46),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (90, 90, 90), 1, cv2.LINE_AA)
    left, right, top, bottom = 45, width - 15, 60, height - 70
    all_a = [a for s in series.values() for a in s[1] if a is not None]
    lo, hi = min(-20.0, min(all_a)), max(60.0, max(all_a))
    t_max = max(s[0][-1] for s in series.values())
    def xy(t, a):
        return (int(left + (right - left) * t / t_max),
                int(bottom - (bottom - top) * (a - lo) / (hi - lo)))
    cv2.rectangle(panel, (left, top), (right, bottom), (200, 200, 200), 1)
    _, y0 = xy(0, 0)
    cv2.line(panel, (left, y0), (right, y0), (160, 160, 160), 1)
    cv2.putText(panel, "0", (left - 18, y0 + 4), cv2.FONT_HERSHEY_SIMPLEX,
                0.45, (90, 90, 90), 1, cv2.LINE_AA)
    for side, (ts, angles) in series.items():
        colour = COLOURS[side][::-1]
        pts = [xy(t, a) for t, a in zip(ts, angles)
               if a is not None and t <= t_now]
        for p, q in zip(pts, pts[1:]):
            cv2.line(panel, p, q, colour, 2)
        if pts:
            cv2.circle(panel, pts[-1], 5, colour, -1)
        cv2.putText(panel, side, (left + (0 if side == "left" else 70),
                                   bottom + 22),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, colour, 2, cv2.LINE_AA)
    cx, _ = xy(t_now, 0)
    cv2.line(panel, (cx, top), (cx, bottom), (60, 60, 220), 1)
    cv2.putText(panel, f"t = {t_now:.1f} s", (left, bottom + 48),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (30, 30, 30), 1, cv2.LINE_AA)
    cv2.putText(panel, "noise-dominated at this range",
                (left + 110, bottom + 48), cv2.FONT_HERSHEY_SIMPLEX, 0.45,
                (150, 60, 60), 1, cv2.LINE_AA)
    return panel


def build_run(cv2, np, outputs: Path, clips: Path, out: Path, run: str):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from cai_gait.composite import build_composite
    video_key = run.split("_")[0]
    sample_name, seg_start = SAMPLES[video_key]
    sample = clips / sample_name
    if not sample.exists():
        print(f"skip {run}: {sample} not found", file=sys.stderr)
        return None
    stats = json.loads((outputs / run / "stats.json").read_text())
    crop = stats["crop"]
    import cv2 as _cv2
    _cap = _cv2.VideoCapture(str(sample))
    _w = int(_cap.get(_cv2.CAP_PROP_FRAME_WIDTH))
    _h = int(_cap.get(_cv2.CAP_PROP_FRAME_HEIGHT))
    _cap.release()
    precropped = (_w, _h) == (crop[2] - crop[0], crop[3] - crop[1])
    landmarks = read_csv(outputs / run / "landmarks.csv")
    angles = read_csv(outputs / run / "angles.csv")
    by_time: dict[float, dict] = {}
    for r in landmarks:
        t = float(r["timestamp_s"]) - seg_start
        by_time.setdefault(t, {})[r["landmark"]] = (
            float(r["x_px"]) - (crop[0] if precropped else 0),
            float(r["y_px"]) - (crop[1] if precropped else 0))
    sampled = sorted(by_time.items())
    series = {}
    for side in ("left", "right"):
        rows = [r for r in angles if r["side"] == side]
        series[side] = ([float(r["timestamp_s"]) - seg_start for r in rows],
                        [float(r["angle_deg"]) if r["angle_deg"] else None
                         for r in rows])
    model = "RTMPose WholeBody" if "rtmpose" in run else "MediaPipe"
    # Full source fps with interpolated landmarks = smooth motion
    # (sampled-frames-only encoding at fps/stride dragged/stuttered).
    result = build_composite(
        cv2, np, sample, sampled, series,
        [0, 0, _w, _h] if precropped else crop,
        title=f"{video_key} - {model}", model=model,
        mp4_path=out / f"{run}_side_by_side.mp4",
        gif_path=out / f"{run}_side_by_side.gif",
        overlay_path=out / f"{run}_overlay_h264.mp4")
    print(run, result)
    return result["mp4"]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outputs", default="outputs")
    ap.add_argument("--clips", default="examples",
                    help="folder with lab_video*_walking_*.mp4 sample clips")
    ap.add_argument("--out", default="examples")
    ap.add_argument("--runs", nargs="*", default=RUNS)
    args = ap.parse_args()
    import cv2
    import numpy as np
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for run in args.runs:
        build_run(cv2, np, Path(args.outputs), Path(args.clips), out, run)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
