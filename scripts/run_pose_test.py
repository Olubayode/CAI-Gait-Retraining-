#!/usr/bin/env python3
"""Run a pose adapter on a video segment and write test deliverables.

Example (lab video, participant cropped, fixed person box for RTMPose):

    python scripts/run_pose_test.py --adapter rtmpose_wholebody \
        --video lab.mp4 --label video1 --start 50 --end 70 \
        --crop 250,0,620,460 --person-box 60,20,330,430 --stride 2 \
        --out outputs/video1_rtmpose

Outputs: landmarks.csv, angles.csv, stats.json, overlay PNGs at sampled
times, and a cropped overlay clip (overlay.mp4).  Research only; angles
are projected proxies, not validated clinical measurements.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cai_gait.adapters import MediaPipeAdapter, RTMPoseWholeBodyAdapter
from cai_gait.events import kinematic_initial_contacts
from cai_gait.geometry import frontal_plane_angle_deg
from cai_gait.landmarks import LANDMARKS_PER_SIDE, SIDES, FrameLandmarks
from cai_gait.quality import assess_frame, coverage

COLOURS = {"left": (60, 200, 255), "right": (80, 255, 120)}  # BGR


def parse_box(text: str | None):
    if not text:
        return None
    parts = tuple(float(v) for v in text.split(","))
    if len(parts) != 4:
        raise argparse.ArgumentTypeError("box must be x0,y0,x1,y1")
    return parts


def angle_for(frame: FrameLandmarks, side: str, image_height: int) -> float | None:
    pts = frame.side_points(side)

    def up(name: str) -> tuple[float, float]:
        lm = pts[name]
        return (lm.x, image_height - lm.y)

    try:
        return frontal_plane_angle_deg(up("knee"), up("ankle"),
                                       up("small_toe"), up("big_toe"))
    except ValueError:
        return None


def draw_overlay(cv2, image, frame: FrameLandmarks, crop, scale: float = 2.0):
    x0, y0 = (crop[0], crop[1]) if crop else (0, 0)
    canvas = cv2.resize(image, None, fx=scale, fy=scale,
                        interpolation=cv2.INTER_CUBIC)

    def pt(name: str):
        lm = frame.get(name)
        return (int((lm.x - x0) * scale), int((lm.y - y0) * scale))

    for side in SIDES:
        colour = COLOURS[side]
        for a, b in (("knee", "ankle"), ("ankle", "heel"),
                     ("heel", "big_toe"), ("small_toe", "big_toe")):
            cv2.line(canvas, pt(f"{side}_{a}"), pt(f"{side}_{b}"), colour, 2)
        for part in LANDMARKS_PER_SIDE:
            lm = frame.get(f"{side}_{part}")
            p = pt(lm.name)
            cv2.circle(canvas, p, 5, colour, -1)
            cv2.putText(canvas, part, (p[0] + 7, p[1] - 5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, colour, 1, cv2.LINE_AA)
    cv2.putText(canvas, f"{frame.source}  t={frame.timestamp_s:.2f}s",
                (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2,
                cv2.LINE_AA)
    return canvas


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--adapter", choices=["rtmpose_wholebody", "mediapipe_pose"],
                    required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--crop", type=parse_box, default=None)
    ap.add_argument("--person-box", type=parse_box, default=None,
                    help="RTMPose only: fixed person box in cropped pixels")
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--out", required=True)
    ap.add_argument("--overlay-count", type=int, default=6)
    ap.add_argument("--no-clip", action="store_true")
    args = ap.parse_args()

    import cv2

    crop = tuple(int(v) for v in args.crop) if args.crop else None
    if args.adapter == "rtmpose_wholebody":
        adapter = RTMPoseWholeBodyAdapter(person_box=args.person_box)
    else:
        adapter = MediaPipeAdapter(upscale=2.0)

    out = Path(args.out)
    (out / "overlays").mkdir(parents=True, exist_ok=True)

    frames = list(adapter.estimate(args.video, crop=crop, start_s=args.start,
                                   end_s=args.end, frame_stride=args.stride))
    if not frames:
        print("no frames detected", file=sys.stderr)
        return 1

    cap = cv2.VideoCapture(args.video)
    image_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0

    # Landmarks CSV (long format).
    with open(out / "landmarks.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["frame_index", "timestamp_s", "landmark", "x_px", "y_px",
                    "confidence", "visible"])
        for f in frames:
            for lm in f.landmarks:
                w.writerow([f.frame_index, f"{f.timestamp_s:.4f}", lm.name,
                            f"{lm.x:.2f}", f"{lm.y:.2f}",
                            f"{lm.confidence:.3f}", int(lm.visible)])

    # Angles + quality per side.
    rows: list[dict] = []
    stats: dict = {
        "label": args.label, "adapter": args.adapter,
        "segment_s": [args.start, args.end], "crop": crop,
        "person_box": args.person_box, "frame_stride": args.stride,
        "frames_processed_estimate": int(
            ((args.end or frames[-1].timestamp_s) - args.start) * fps / args.stride),
        "frames_detected": len(frames), "sides": {},
    }
    for side in SIDES:
        angles, widths, foot_conf, assessments = [], [], [], []
        heel_height, timestamps = [], []
        for f in frames:
            ang = angle_for(f, side, image_height)
            pts = f.side_points(side)
            width = abs(pts["big_toe"].x - pts["small_toe"].x)
            widths.append(width)
            foot_conf += [pts[p].confidence for p in ("heel", "big_toe", "small_toe")]
            assessments.append(assess_frame(f, side))
            heel_height.append(-pts["heel"].y)
            timestamps.append(f.timestamp_s)
            if ang is not None:
                angles.append(ang)
            rows.append({"frame_index": f.frame_index,
                         "timestamp_s": round(f.timestamp_s, 4), "side": side,
                         "angle_deg": None if ang is None else round(ang, 3),
                         "foot_width_px": round(width, 2),
                         "quality_usable": assessments[-1].usable})
        # Smooth heel height (5-sample moving average) before event proxy.
        smoothed = [
            statistics.mean(heel_height[max(0, i - 2):i + 3])
            for i in range(len(heel_height))
        ]
        events = kinematic_initial_contacts(timestamps, smoothed,
                                            min_stride_s=0.80)
        ic_angles = []
        for ev in events:
            ang = angle_for(frames[ev.index], side, image_height)
            if ang is not None:
                ic_angles.append(round(ang, 2))
        stats["sides"][side] = {
            "quality_coverage": round(coverage(assessments), 3),
            "median_foot_width_px": round(statistics.median(widths), 1),
            "mean_foot_confidence": round(statistics.mean(foot_conf), 3),
            "angle_deg_mean": round(statistics.mean(angles), 2) if angles else None,
            "angle_deg_sd": round(statistics.pstdev(angles), 2) if len(angles) > 1 else None,
            "angle_deg_p5_p95": [
                round(sorted(angles)[int(0.05 * len(angles))], 2),
                round(sorted(angles)[int(0.95 * len(angles)) - 1], 2)] if angles else None,
            "kinematic_initial_contacts": len(events),
            "angle_at_initial_contact_deg": ic_angles,
            "angle_at_ic_median_deg": round(statistics.median(ic_angles), 2) if ic_angles else None,
            "angle_at_ic_iqr_deg": (
                round(statistics.quantiles(ic_angles, n=4)[2]
                      - statistics.quantiles(ic_angles, n=4)[0], 2)
                if len(ic_angles) >= 4 else None),
        }

    with open(out / "angles.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (out / "stats.json").write_text(json.dumps(stats, indent=2))

    # Overlay stills at evenly spaced detected frames.
    picks = [frames[int(i * (len(frames) - 1) / max(args.overlay_count - 1, 1))]
             for i in range(args.overlay_count)]
    for f in picks:
        cap.set(cv2.CAP_PROP_POS_FRAMES, f.frame_index)
        ok, image = cap.read()
        if not ok:
            continue
        if crop:
            image = image[crop[1]:crop[3], crop[0]:crop[2]]
        canvas = draw_overlay(cv2, image, f, crop)
        cv2.imwrite(str(out / "overlays" /
                        f"{args.label}_{args.adapter}_t{f.timestamp_s:06.2f}s.png"),
                    canvas)

    # Overlay clip: re-decode segment frames that have landmarks.
    if not args.no_clip:
        by_index = {f.frame_index: f for f in frames}
        writer = None
        cap.set(cv2.CAP_PROP_POS_FRAMES, min(by_index))
        idx = min(by_index) - 1
        while idx < max(by_index):
            ok, image = cap.read()
            if not ok:
                break
            idx += 1
            if idx not in by_index:
                continue
            if crop:
                image = image[crop[1]:crop[3], crop[0]:crop[2]]
            canvas = draw_overlay(cv2, image, by_index[idx], crop, scale=1.5)
            if writer is None:
                h, w = canvas.shape[:2]
                writer = cv2.VideoWriter(
                    str(out / "overlay.mp4"),
                    cv2.VideoWriter_fourcc(*"mp4v"), fps / args.stride, (w, h))
            writer.write(canvas)
        if writer is not None:
            writer.release()
    cap.release()
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
