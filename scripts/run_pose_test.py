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

from cai_gait.adapters import (MediaPipeAdapter, RTMPoseWholeBodyAdapter,
                               RTMW3DAdapter)
from cai_gait.events import kinematic_initial_contacts
from cai_gait.geometry import frontal_plane_angle_deg, frontal_roll_3d_deg
from cai_gait.landmarks import LANDMARKS_PER_SIDE, SIDES, FrameLandmarks
from cai_gait.composite import build_composite, composite_frame, ffmpeg_exe
from cai_gait.convention import Convention
from cai_gait.manifest import build_manifest, write_manifest
from cai_gait.quality import assess_frame, coverage
from cai_gait.cameras import resolve_camera_setup
from cai_gait.views import CAMERA_VIEWS, VIEW_GUIDANCE, view_warnings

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


def angle_3d_for(frame: FrameLandmarks, side: str) -> float | None:
    """Exploratory RTMW3D 3D frontal roll; None for 2D adapters."""
    if frame.metres_per_px is None:
        return None
    pts = frame.side_points(side)
    if any(pts[n].z is None for n in pts):
        return None
    k = frame.metres_per_px

    def pt(name: str):
        lm = pts[name]
        return (lm.x * k, -lm.y * k, lm.z)

    try:
        return frontal_roll_3d_deg(pt("knee"), pt("ankle"), pt("heel"),
                                   pt("small_toe"), pt("big_toe"))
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
    ap.add_argument("--adapter", choices=["rtmpose_wholebody", "mediapipe_pose", "rtmw3d"],
                    required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--label", required=True)
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--crop", type=parse_box, default=None)
    ap.add_argument("--person-box", type=parse_box, default=None,
                    help="RTMPose/RTMW3D: fixed person box in cropped pixels")
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--device", choices=["cpu","cuda"], default="cpu",
                    help="RTMPose/RTMW3D inference device (default cpu; cuda needs onnxruntime-gpu)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--overlay-count", type=int, default=6)
    ap.add_argument("--no-clip", action="store_true")
    ap.add_argument("--view", choices=list(CAMERA_VIEWS), default=None,
                    help="single-camera phone position; if omitted and "
                         "run in an interactive terminal you will be "
                         "asked to select; otherwise defaults to rear. "
                         "One camera tracks BOTH legs — you are never "
                         "asked which camera is for right/left")
    ap.add_argument("--cameras", type=int, default=1,
                    help="number of cameras (default 1). With 2+, you "
                         "assign which camera focuses on the right leg "
                         "and which on the left leg, each position "
                         "selectable via --right-camera-view / "
                         "--left-camera-view (prompted when interactive)")
    ap.add_argument("--right-camera-view", choices=list(CAMERA_VIEWS),
                    default=None,
                    help="multi-camera only: position of the camera "
                         "focusing on the RIGHT leg "
                         "(default rear-oblique-right)")
    ap.add_argument("--left-camera-view", choices=list(CAMERA_VIEWS),
                    default=None,
                    help="multi-camera only: position of the camera "
                         "focusing on the LEFT leg "
                         "(default rear-oblique-left)")
    ap.add_argument("--camera", action="append", default=None,
                    metavar="ID=VIEW:FOCUS",
                    help="explicit camera assignment, repeatable, e.g. "
                         "--camera camR=rear-oblique-right:right "
                         "--camera camL=rear-oblique-left:left")
    ap.add_argument("--camera-id", default=None,
                    help="which camera of the setup recorded THIS video "
                         "(default: the single camera, or camera-right "
                         "in multi-camera mode)")
    ap.add_argument("--display", action="store_true",
                    help="show a live OpenCV window (original | overlay | "
                         "live angle graph) while the model runs; press q "
                         "to stop the display. Headless-safe: warns and "
                         "continues if no display is available")
    ap.add_argument("--no-save-media", action="store_true",
                    help="do not auto-save side-by-side MP4/GIF + overlay "
                         "clip after the run (auto-save is the default)")
    args = ap.parse_args()
    setup = resolve_camera_setup(
        camera_count=args.cameras, view=args.view,
        right_camera_view=args.right_camera_view,
        left_camera_view=args.left_camera_view, specs=args.camera,
        interactive=sys.stdin.isatty())
    this_camera = setup.get(
        args.camera_id or ("camera-1" if setup.is_single
                           else "camera-right"))
    args.view = this_camera.view
    if setup.is_single:
        print(f"Single camera ({this_camera.camera_id}) at {args.view}, "
              "tracking both legs — "
              f"{VIEW_GUIDANCE[args.view]}")
    else:
        for cam in setup.cameras:
            print(f"Camera {cam.camera_id}: {cam.view}, "
                  f"focuses on the {cam.focus_leg} leg")
        print(f"This video: {this_camera.camera_id} "
              f"({this_camera.focus_leg} leg, {args.view})")
    for warning in view_warnings(args.view):
        print(f"WARNING: {warning}")

    import cv2

    crop = tuple(int(v) for v in args.crop) if args.crop else None
    if args.adapter == "rtmpose_wholebody":
        adapter = RTMPoseWholeBodyAdapter(person_box=args.person_box, device=args.device)
    elif args.adapter == "rtmw3d":
        adapter = RTMW3DAdapter(person_box=args.person_box, device=args.device)
    else:
        adapter = MediaPipeAdapter(upscale=2.0)

    out = Path(args.out)
    (out / "overlays").mkdir(parents=True, exist_ok=True)

    frames = []
    cap_live = cv2.VideoCapture(args.video) if args.display else None
    display_ok = args.display
    live_series = {"left": ([], []), "right": ([], [])}
    model_name = {"rtmpose_wholebody": "RTMPose WholeBody",
                  "rtmw3d": "RTMW3D (monocular 3D)",
                  "mediapipe_pose": "MediaPipe"}[args.adapter]
    for f in adapter.estimate(args.video, crop=crop, start_s=args.start,
                              end_s=args.end, frame_stride=args.stride):
        frames.append(f)
        if display_ok:
            try:
                height = int(cap_live.get(cv2.CAP_PROP_FRAME_HEIGHT))
                for side in SIDES:
                    live_series[side][0].append(f.timestamp_s - args.start)
                    live_series[side][1].append(angle_for(f, side, height))
                cap_live.set(cv2.CAP_PROP_POS_FRAMES, f.frame_index)
                ok, image = cap_live.read()
                if ok:
                    pts = {lm.name: (lm.x, lm.y) for lm in f.landmarks}
                    use_crop = crop or (0, 0, image.shape[1], image.shape[0])
                    composite, _ = composite_frame(
                        cv2, __import__("numpy"), image, pts, use_crop,
                        live_series, f.timestamp_s - args.start,
                        f"{args.label} - {model_name} - view: {args.view}",
                        model_name)
                    cv2.imshow("CAI gait - original | overlay | live graph "
                               "(q to stop display)", composite)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        display_ok = False
                        cv2.destroyAllWindows()
            except Exception as exc:  # headless / no GUI: warn, keep saving
                print(f"WARNING: live display unavailable ({exc}); "
                      "continuing without display, outputs still saved.",
                      file=sys.stderr)
                display_ok = False
    if cap_live is not None:
        cap_live.release()
        try:
            cv2.destroyAllWindows()
        except Exception:
            pass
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
                    "z_m", "confidence", "visible"])
        for f in frames:
            for lm in f.landmarks:
                w.writerow([f.frame_index, f"{f.timestamp_s:.4f}", lm.name,
                            f"{lm.x:.2f}", f"{lm.y:.2f}",
                            "" if lm.z is None else f"{lm.z:.4f}",
                            f"{lm.confidence:.3f}", int(lm.visible)])

    # Angles + quality per side.
    rows: list[dict] = []
    stats: dict = {
        "label": args.label, "adapter": args.adapter,
        "camera_view": args.view,
        "camera_setup": setup.to_dict(),
        "this_camera": this_camera.to_dict(),
        "camera_view_guidance": VIEW_GUIDANCE[args.view],
        "camera_view_warnings": view_warnings(args.view),
        "camera_view_validated": args.view == "rear",
        "segment_s": [args.start, args.end], "crop": crop,
        "person_box": args.person_box, "frame_stride": args.stride,
        "frames_processed_estimate": int(
            ((args.end or frames[-1].timestamp_s) - args.start) * fps / args.stride),
        "frames_detected": len(frames), "sides": {},
    }
    for side in SIDES:
        angles, angles_3d, widths, foot_conf, assessments = [], [], [], [], []
        heel_height, timestamps = [], []
        for f in frames:
            ang = angle_for(f, side, image_height)
            ang3 = angle_3d_for(f, side)
            pts = f.side_points(side)
            width = abs(pts["big_toe"].x - pts["small_toe"].x)
            widths.append(width)
            foot_conf += [pts[p].confidence for p in ("heel", "big_toe", "small_toe")]
            assessments.append(assess_frame(f, side))
            heel_height.append(-pts["heel"].y)
            timestamps.append(f.timestamp_s)
            if ang is not None:
                angles.append(ang)
            if ang3 is not None:
                angles_3d.append(ang3)
            rows.append({"frame_index": f.frame_index,
                         "timestamp_s": round(f.timestamp_s, 4), "side": side,
                         "angle_deg": None if ang is None else round(ang, 3),
                         "angle_3d_deg": None if ang3 is None else round(ang3, 3),
                         "foot_width_px": round(width, 2),
                         "quality_usable": assessments[-1].usable})
        # Smooth heel height (5-sample moving average) before event proxy.
        smoothed = [
            statistics.mean(heel_height[max(0, i - 2):i + 3])
            for i in range(len(heel_height))
        ]
        events = kinematic_initial_contacts(timestamps, smoothed,
                                            min_stride_s=0.80)
        ic_angles, ic_angles_3d = [], []
        for ev in events:
            ang = angle_for(frames[ev.index], side, image_height)
            if ang is not None:
                ic_angles.append(round(ang, 2))
            ang3 = angle_3d_for(frames[ev.index], side)
            if ang3 is not None:
                ic_angles_3d.append(round(ang3, 2))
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
            "angle_3d_deg_mean": round(statistics.mean(angles_3d), 2) if angles_3d else None,
            "angle_3d_deg_sd": round(statistics.pstdev(angles_3d), 2) if len(angles_3d) > 1 else None,
            "angle_3d_at_initial_contact_deg": ic_angles_3d,
            "angle_3d_at_ic_median_deg": round(statistics.median(ic_angles_3d), 2) if ic_angles_3d else None,
        }

    with open(out / "angles.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (out / "stats.json").write_text(json.dumps(stats, indent=2))
    write_manifest(out / "manifest.json", build_manifest(
        Convention(), args.adapter,
        inputs={"video": str(args.video), "label": args.label,
                "model_url": getattr(adapter, "model_url", None),
                "segment_s": [args.start, args.end], "crop": crop,
                "camera_view": args.view,
                "camera_setup": setup.to_dict(),
                "this_camera": this_camera.to_dict(),
        "camera_setup": setup.to_dict(),
        "this_camera": this_camera.to_dict(),
                "camera_view_guidance": VIEW_GUIDANCE[args.view],
                "camera_view_warnings": view_warnings(args.view)},
        outputs={"landmarks_csv": "landmarks.csv",
                 "angles_csv": "angles.csv", "stats_json": "stats.json"}))

    # Auto-save side-by-side MP4 + GIF + overlay clip (smooth, full fps).
    if not args.no_save_media and crop:
        import numpy as np
        sampled = [(f.timestamp_s - args.start,
                    {lm.name: (lm.x, lm.y) for lm in f.landmarks})
                   for f in frames]
        series = {}
        for side in SIDES:
            srows = [r for r in rows if r["side"] == side]
            series[side] = ([r["timestamp_s"] - args.start for r in srows],
                            [r["angle_deg"] for r in srows])
        # Composite needs a clip starting at the segment; use a temp
        # segment file when start > 0 via ffmpeg trim.
        seg_video = Path(args.video)
        if args.start > 0:
            seg_video = out / "_segment.mp4"
            import subprocess
            dur = (args.end - args.start) if args.end else None
            cmd = [ffmpeg_exe(), "-y", "-v", "error", "-ss", str(args.start),
                   "-i", str(args.video)]
            if dur:
                cmd += ["-t", str(dur)]
            cmd += ["-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(seg_video)]
            subprocess.run(cmd, check=True)
        try:
            media = build_composite(
                cv2, np, seg_video, sampled, series, crop,
                title=f"{args.label} - {model_name} - view: {args.view}",
                model=model_name,
                mp4_path=out / "side_by_side.mp4",
                gif_path=out / "side_by_side.gif",
                overlay_path=out / "overlay_h264.mp4")
        except Exception as exc:  # e.g. ffmpeg missing on Windows
            media = {"error": f"side-by-side media unavailable: {exc}"}
            print(f"WARNING: {media['error']}", file=sys.stderr)
        print("Auto-saved media:", json.dumps(media, indent=2))
        stats["media"] = media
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
