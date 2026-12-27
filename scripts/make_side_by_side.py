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
lab_video2_walking_308-328s.mp4 (public test-run footage). Landmark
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
           "video2": ("lab_video2_walking_308-328s.mp4", 308.0)}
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
    video_key = run.split("_")[0]
    sample_name, seg_start = SAMPLES[video_key]
    sample = clips / sample_name
    if not sample.exists():
        print(f"skip {run}: {sample} not found", file=sys.stderr)
        return None
    stats = json.loads((outputs / run / "stats.json").read_text())
    crop = stats["crop"]
    landmarks = read_csv(outputs / run / "landmarks.csv")
    angles = read_csv(outputs / run / "angles.csv")
    by_frame: dict[int, dict] = {}
    for r in landmarks:
        by_frame.setdefault(int(r["frame_index"]), {})[r["landmark"]] = (
            float(r["x_px"]), float(r["y_px"]))
    series = {}
    for side in ("left", "right"):
        rows = [r for r in angles if r["side"] == side]
        series[side] = ([float(r["timestamp_s"]) - seg_start for r in rows],
                        [float(r["angle_deg"]) if r["angle_deg"] else None
                         for r in rows])
    frame_times = {}
    for r in landmarks:
        frame_times[int(r["frame_index"])] = float(r["timestamp_s"]) - seg_start

    cap = cv2.VideoCapture(str(sample))
    fps_src = cap.get(cv2.CAP_PROP_FPS) or 29.97
    panel_h = 460
    crop_w, crop_h = crop[2] - crop[0], crop[3] - crop[1]
    panel_w = int(crop_w * panel_h / crop_h)
    graph_w = 520
    total_w = panel_w * 2 + graph_w
    total_w += total_w % 2
    out_fps = fps_src / stats.get("frame_stride", 2)
    model = "RTMPose WholeBody" if "rtmpose" in run else "MediaPipe"
    title = f"{video_key} - {model}"

    mp4_path = out / f"{run}_side_by_side.mp4"
    writer = ffmpeg_writer(mp4_path, total_w, panel_h, out_fps)
    gif_frames = []
    overlay_writer = ffmpeg_writer(out / f"{run}_overlay_h264.mp4",
                                   panel_w + panel_w % 2, panel_h, out_fps)
    written = 0
    # Sequential decode (seeking per frame is very slow); landmark frames
    # are every `frame_stride` source frames from the segment start.
    stride = stats.get("frame_stride", 2)
    wanted = {i: fi for i, fi in enumerate(sorted(by_frame))}
    src_idx = -1
    while written < len(by_frame):
        ok, frame = cap.read()
        if not ok:
            break
        src_idx += 1
        if src_idx % stride != 0:
            continue
        order = src_idx // stride
        if order not in wanted:
            break
        frame_index = wanted[order]
        t = frame_times[frame_index]
        cropped = frame[crop[1]:crop[3], crop[0]:crop[2]]
        cropped = cv2.resize(cropped, (panel_w, panel_h))
        scale = panel_h / crop_h
        pts = {k: (crop[0] + (x - crop[0]) * scale,
                   crop[1] + (y - crop[1]) * scale)
               for k, (x, y) in by_frame[frame_index].items()}
        overlay = draw_landmarks(cv2, cropped.copy(), pts, crop)
        # Coloured panel labels on a dark banner for readability:
        # "original" in blue, model name in purple (BGR order).
        for img, text, colour in (
                (cropped, "original", (255, 90, 0)),      # blue
                (overlay, model, (230, 60, 200))):        # purple
            (tw, th), _ = cv2.getTextSize(
                text, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)
            banner = img.copy()
            cv2.rectangle(banner, (4, 4), (tw + 20, th + 20),
                          (20, 20, 20), -1)
            cv2.addWeighted(banner, 0.55, img, 0.45, 0, img)
            cv2.putText(img, text, (12, th + 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 4,
                        cv2.LINE_AA)  # dark outline/shadow
            cv2.putText(img, text, (12, th + 12),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.75, colour, 2,
                        cv2.LINE_AA)
        graph = graph_panel(cv2, np, graph_w, panel_h, series, t, title)
        composite = np.hstack([cropped, overlay, graph])
        if composite.shape[1] < total_w:
            composite = np.pad(composite,
                               ((0, 0), (0, total_w - composite.shape[1]),
                                (0, 0)), mode="edge")
        writer.stdin.write(composite.tobytes())
        ov = overlay
        if ov.shape[1] % 2:
            ov = np.pad(ov, ((0, 0), (0, 1), (0, 0)), mode="edge")
        overlay_writer.stdin.write(ov.tobytes())
        if written % 3 == 0 and t <= 10.0:  # GIF: first 10 s, ~5 fps
            gif_frames.append(cv2.resize(composite, (900, int(900 * panel_h / total_w))))
        written += 1
    writer.stdin.close(); writer.wait()
    overlay_writer.stdin.close(); overlay_writer.wait()
    cap.release()

    gif_path = out / f"{run}_side_by_side.gif"
    if gif_frames:
        h, w = gif_frames[0].shape[:2]
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
             "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", "5", "-i", "-",
             "-vf", "split[s0][s1];[s0]palettegen=max_colors=128[p];"
                    "[s1][p]paletteuse=dither=bayer", str(gif_path)],
            stdin=subprocess.PIPE)
        for fr in gif_frames:
            proc.stdin.write(fr.tobytes())
        proc.stdin.close(); proc.wait()
    print(run, "frames", written, "->", mp4_path, gif_path)
    return mp4_path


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
