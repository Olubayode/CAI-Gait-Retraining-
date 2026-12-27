#!/usr/bin/env python3
"""Run RTMPose + MediaPipe + RTMW3D on a rendered synthetic closer-view video.

Renders a synthetic rear-view walker framed hips-to-shoes in portrait
phone format so the shoe spans >100 px (the closer-phone target), with
known ground-truth inversion per frame/side, then runs all three pose models
on the rendered video and measures detection, quality coverage, shoe
width and angle error vs the known truth.

Honest scope: the walker is a rendered mannequin, not a real person.
This tests whether the models can detect/track large, clearly visible
legs/shoes and recover the rendered toe-line tilt; it does NOT prove
accuracy on real anatomy (that needs paired Vicon/Bertec validation).
MediaPipe has no big/small-toe separation, so its angle is expected to
stay gate-rejected (0% coverage) regardless of shoe size.

    .venv/bin/python scripts/make_synthetic_closer_models.py
"""
from __future__ import annotations

import csv
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cai_gait.synthetic import (  # noqa: E402
    SyntheticViewConfig, project_point, recover_inversion_deg,
    synthetic_3d_frame, synthetic_truth_deg, synthetic_view_frame,
)

W, H, FPS, FRAMES = 1080, 1920, 30, 180
CFG = SyntheticViewConfig(
    image_width=W, image_height=H, fps=FPS, camera_distance_m=1.2,
    camera_height_m=0.60, look_at_m=(0.0, 0.88, 0.0), focal_px=1400.0,
    noise_px=0.0)


def render_video(path: Path) -> list[dict]:
    """Render the synthetic walker; return per-frame/side truth rows."""
    import cv2
    import numpy as np

    def proj(pt):
        x, y, _ = project_point(pt, 0.0, CFG)  # rear view
        return int(x), int(y)

    def thick(img, a, b, colour, width):
        cv2.line(img, a, b, colour, width, cv2.LINE_AA)
        cv2.circle(img, a, width // 2, colour, -1, cv2.LINE_AA)
        cv2.circle(img, b, width // 2, colour, -1, cv2.LINE_AA)

    path.parent.mkdir(parents=True, exist_ok=True)
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"),
                             FPS, (W, H))
    rows: list[dict] = []
    for i in range(FRAMES):
        phase = 2 * math.pi * i / 45.0  # 1.5 s gait cycle
        legs = synthetic_3d_frame(phase)
        sway = 0.025 * math.sin(phase)
        for _side in legs:
            for _part in legs[_side]:
                _x, _y, _z = legs[_side][_part]
                legs[_side][_part] = (_x + sway, _y, _z)
        img = np.zeros((H, W, 3), np.uint8)
        for y in range(H):
            img[y, :] = (208 - y // 14, 202 - y // 16, 192 - y // 18)
        # Treadmill belt + handrails.
        cv2.rectangle(img, (190, 1620), (890, H), (45, 45, 48), -1)
        for x in range(230, 890, 75):
            cv2.line(img, (x, 1620), (x - 30, H), (72, 72, 78), 3)
        cv2.rectangle(img, (175, 1592), (905, 1624), (95, 95, 100), -1)
        thick(img, (200, 1620), (150, 760), (82, 82, 88), 17)
        thick(img, (880, 1620), (930, 760), (82, 82, 88), 17)
        thick(img, (150, 760), (930, 760), (82, 82, 88), 13)
        hip = {"left": proj((-0.11 + sway, 0.96, 0.0)),
               "right": proj((0.11 + sway, 0.96, 0.0))}
        # Far leg first (larger z = farther from the rear camera).
        for side in sorted(("left", "right"),
                           key=lambda s: -legs[s]["ankle"][2]):
            knee = proj(legs[side]["knee"])
            ankle = proj(legs[side]["ankle"])
            heel = proj(legs[side]["heel"])
            big = proj(legs[side]["big_toe"])
            small = proj(legs[side]["small_toe"])
            skin = (95, 140, 185) if side == "left" else (85, 130, 175)
            thick(img, hip[side], knee, skin, 94)    # thigh
            thick(img, knee, ankle, skin, 64)         # shank / calf
            thick(img, ankle, heel, (242, 242, 242), 40)  # sock
            cx, cy = (big[0] + small[0]) // 2, (big[1] + small[1]) // 2
            shoe_colour = (40, 40, 130) if side == "left" else (40, 95, 40)
            ang = math.degrees(math.atan2(big[1] - small[1],
                                          big[0] - small[0]))
            width_px = int(math.hypot(big[0] - small[0],
                                      big[1] - small[1]))
            # Shoe from behind: rounded rectangle (heel counter/upper)
            # aligned with the toe line, white sole along its base.
            box = cv2.boxPoints(((cx, cy - 22), (width_px + 34, 86), ang))
            cv2.fillPoly(img, [box.astype(np.int32)], shoe_colour,
                         cv2.LINE_AA)
            cv2.ellipse(img, (cx, cy - 58), (width_px // 2, 30), ang,
                        0, 360, shoe_colour, -1, cv2.LINE_AA)
            thick(img, (small[0] - 8, small[1] + 16),
                  (big[0] + 8, big[1] + 16), (246, 246, 246), 15)
        # Torso (shirt) and swinging arms help person detection.
        shoulder = {"left": proj((-0.21 + sway, 1.42, 0.0)),
                    "right": proj((0.21 + sway, 1.42, 0.0))}
        torso = np.array([
            (shoulder["left"][0] - 42, shoulder["left"][1] + 30),
            (shoulder["right"][0] + 42, shoulder["right"][1] + 30),
            (hip["right"][0] + 92, hip["right"][1] - 40),
            (hip["left"][0] - 92, hip["left"][1] - 40)], np.int32)
        cv2.fillPoly(img, [torso], (150, 90, 40), cv2.LINE_AA)
        for side, sign in (("left", -1), ("right", 1)):
            swing = math.sin(phase + (0 if side == "right" else math.pi))
            elbow = (shoulder[side][0] + sign * 55,
                     shoulder[side][1] + 300)
            hand = (elbow[0] + sign * int(35 * swing), elbow[1] + 285)
            thick(img, shoulder[side], elbow, (150, 90, 40), 60)
            thick(img, elbow, hand, (95, 140, 185), 46)
            cv2.circle(img, hand, 30, (95, 140, 185), -1, cv2.LINE_AA)
        # Neck + head (back of head, hair).
        neck = proj((sway, 1.47, 0.0))
        head = proj((sway, 1.60, 0.0))
        thick(img, neck, head, (95, 140, 185), 44)
        # Back of head: hair covers the whole oval (no face/ears, so
        # models read this as rear view and do not swap left/right).
        cv2.ellipse(img, head, (68, 86), 0, 0, 360, (35, 30, 28),
                    -1, cv2.LINE_AA)
        cv2.ellipse(img, (head[0], head[1] + 62), (46, 34), 0, 0, 180,
                    (35, 30, 28), -1, cv2.LINE_AA)
        # Shorts over the hips/thigh tops.
        cv2.rectangle(img, (hip["left"][0] - 118, hip["left"][1] - 150),
                      (hip["right"][0] + 118, hip["left"][1] + 105),
                      (42, 42, 48), -1)
        cv2.rectangle(img, (hip["left"][0] - 118, hip["left"][1] + 60),
                      (hip["left"][0] + 88, hip["left"][1] + 175),
                      (42, 42, 48), -1)
        cv2.rectangle(img, (hip["right"][0] - 88, hip["right"][1] + 60),
                      (hip["right"][0] + 118, hip["right"][1] + 175),
                      (42, 42, 48), -1)
        cv2.putText(img, "SYNTHETIC closer rear view", (28, 52),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.05, (30, 30, 30), 2,
                    cv2.LINE_AA)
        writer.write(img)
        frame = synthetic_view_frame(i, phase, "rear", CFG, noise_px=0.0)
        for side in ("left", "right"):
            pts = frame.side_points(side)
            rows.append({
                "frame_index": i, "timestamp_s": round(i / FPS, 4),
                "side": side,
                "ground_truth_inversion_deg": round(
                    synthetic_truth_deg(phase, side), 3),
                "projected_truth_angle_deg": round(
                    recover_inversion_deg(frame, side, H), 3),
                "ground_truth_shoe_width_px": round(
                    abs(pts["big_toe"].x - pts["small_toe"].x), 1),
            })
    writer.release()
    return rows


def _correlation(a: list[float], b: list[float]) -> float | None:
    if len(a) < 3:
        return None
    ma, mb = statistics.mean(a), statistics.mean(b)
    denom = math.sqrt(sum((x - ma) ** 2 for x in a)
                      * sum((y - mb) ** 2 for y in b))
    if denom == 0:
        return None
    return round(sum((x - ma) * (y - mb) for x, y in zip(a, b)) / denom, 3)


def evaluate(adapter, video: Path, truth_rows: list[dict]) -> dict:
    """Run one adapter; compare its angle to the known truth per frame."""
    from cai_gait.geometry import frontal_plane_angle_deg, frontal_roll_3d_deg
    from cai_gait.quality import assess_frame, coverage

    truth = {(r["frame_index"], r["side"]): r for r in truth_rows}
    frames = list(adapter.estimate(str(video), frame_stride=1))
    per_side: dict[str, dict] = {}
    detail: list[dict] = []
    for side in ("left", "right"):
        errors, proj_errors, widths, assessments = [], [], [], []
        errors_3d, angles_3d = [], []
        model_angles, truth_angles = [], []
        for f in frames:
            pts = f.side_points(side)
            width = abs(pts["big_toe"].x - pts["small_toe"].x)
            widths.append(width)
            assessments.append(assess_frame(f, side))

            def up(name):
                lm = pts[name]
                return (lm.x, H - lm.y)

            try:
                angle = frontal_plane_angle_deg(
                    up("knee"), up("ankle"), up("small_toe"), up("big_toe"))
            except ValueError:
                continue
            t = truth.get((f.frame_index, side))
            if t is None:
                continue
            model_angles.append(angle)
            truth_angles.append(t["ground_truth_inversion_deg"])
            errors.append(angle - t["ground_truth_inversion_deg"])
            proj_errors.append(angle - t["projected_truth_angle_deg"])
            angle_3d = None
            if f.metres_per_px is not None and all(
                    pts[n].z is not None for n in pts):
                k = f.metres_per_px
                def pt3(name):
                    lm = pts[name]
                    return (lm.x * k, -lm.y * k, lm.z)
                try:
                    angle_3d = frontal_roll_3d_deg(
                        pt3("knee"), pt3("ankle"), pt3("heel"),
                        pt3("small_toe"), pt3("big_toe"))
                except ValueError:
                    angle_3d = None
            if angle_3d is not None:
                angles_3d.append(angle_3d)
                errors_3d.append(
                    angle_3d - t["ground_truth_inversion_deg"])
            detail.append({
                "frame_index": f.frame_index, "side": side,
                "model_angle_deg": round(angle, 3),
                "model_angle_3d_deg": None if angle_3d is None
                else round(angle_3d, 3),
                "ground_truth_inversion_deg":
                    t["ground_truth_inversion_deg"],
                "error_deg": round(errors[-1], 3),
                "shoe_width_px": round(width, 1),
                "quality_usable": assessments[-1].usable,
            })
        per_side[side] = {
            "quality_coverage_pct": round(100 * coverage(assessments), 1)
            if assessments else 0.0,
            "median_shoe_width_px": round(statistics.median(widths), 1)
            if widths else None,
            "angle_mae_vs_truth_deg": round(
                statistics.mean(abs(e) for e in errors), 2) if errors else None,
            "angle_bias_vs_truth_deg": round(statistics.mean(errors), 2)
            if errors else None,
            "angle_mae_vs_projected_truth_deg": round(
                statistics.mean(abs(e) for e in proj_errors), 2)
            if proj_errors else None,
            "n_angle_frames": len(errors),
            "angle_correlation_with_truth": _correlation(
                model_angles, truth_angles),
            "angle_mae_after_bias_removal_deg": round(
                statistics.mean(
                    abs(e - statistics.mean(errors)) for e in errors), 2)
            if errors else None,
            "angle_3d_mae_vs_truth_deg": round(
                statistics.mean(abs(e) for e in errors_3d), 2)
            if errors_3d else None,
            "angle_3d_bias_vs_truth_deg": round(
                statistics.mean(errors_3d), 2) if errors_3d else None,
            "angle_3d_sd_deg": round(
                statistics.pstdev(angles_3d), 2)
            if len(angles_3d) > 1 else None,
            "angle_3d_correlation_with_truth": _correlation(
                angles_3d, truth_angles[:len(angles_3d)])
            if angles_3d else None,
        }
    return {
        "adapter": adapter.name,
        "frames_total": FRAMES,
        "frames_detected": len(frames),
        "detection_pct": round(100 * len(frames) / FRAMES, 1),
        "sides": per_side,
        "_detail": detail,
        "_frames": frames,
    }


def render_overlay(video: Path, frames, out_path: Path) -> bool:
    """Side-by-side original | RTMW3D overlay MP4 (H.264 via ffmpeg)."""
    import subprocess
    import cv2
    by_index = {f.frame_index: f for f in frames}
    cap = cv2.VideoCapture(str(video))
    tmp = out_path.with_suffix(".tmp.mp4")
    writer = cv2.VideoWriter(str(tmp), cv2.VideoWriter_fourcc(*"mp4v"),
                             FPS, (W, H // 2))
    pairs = [("left_knee", "left_ankle"), ("right_knee", "right_ankle"),
             ("left_ankle", "left_heel"), ("right_ankle", "right_heel"),
             ("left_small_toe", "left_big_toe"),
             ("right_small_toe", "right_big_toe"),
             ("left_heel", "left_big_toe"), ("right_heel", "right_big_toe")]
    idx = 0
    while True:
        ok, img = cap.read()
        if not ok:
            break
        small = cv2.resize(img, (W // 2, H // 2))
        overlay = small.copy()
        f = by_index.get(idx)
        if f is not None:
            def pt(name):
                lm = f.get(name)
                return (int(lm.x / 2), int(lm.y / 2))
            for a, b in pairs:
                cv2.line(overlay, pt(a), pt(b), (255, 0, 255), 3,
                         cv2.LINE_AA)
            for name in ("left_knee", "right_knee", "left_ankle",
                         "right_ankle", "left_heel", "right_heel",
                         "left_big_toe", "right_big_toe",
                         "left_small_toe", "right_small_toe"):
                cv2.circle(overlay, pt(name), 6, (0, 255, 255), -1,
                           cv2.LINE_AA)
        cv2.rectangle(small,(8,8),(190,58),(20,20,20),-1)
        cv2.putText(small, "Original", (16, 44),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 120, 0), 3,
                    cv2.LINE_AA)
        cv2.rectangle(overlay,(8,8),(190,58),(20,20,20),-1)
        cv2.putText(overlay, "RTMW3D", (16, 44),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 0, 255), 3,
                    cv2.LINE_AA)
        import numpy as np
        writer.write(np.hstack([small, overlay]))
        idx += 1
    cap.release(); writer.release()
    r = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(tmp), "-c:v",
         "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         str(out_path)], capture_output=True)
    tmp.unlink(missing_ok=True)
    return r.returncode == 0 and out_path.exists()


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    out = root / "outputs" / "synthetic_closer_models"
    video = out / "synthetic_closer_rear.mp4"
    truth_rows = render_video(video)
    gt_width = statistics.median(
        r["ground_truth_shoe_width_px"] for r in truth_rows)
    print(f"rendered {video}  ground-truth shoe width median "
          f"{gt_width:.1f} px")

    from cai_gait.adapters import (MediaPipeAdapter, RTMPoseWholeBodyAdapter,
                                   RTMW3DAdapter)

    results = []
    for adapter in (RTMPoseWholeBodyAdapter(
                        person_box=(180, 0, 900, H)),
                    MediaPipeAdapter(),
                    RTMW3DAdapter(person_box=(180, 0, 900, H))):
        try:
            res = evaluate(adapter, video, truth_rows)
        except Exception as exc:  # report honestly, keep the other model
            res = {"adapter": adapter.name, "error": str(exc)}
        detail = res.pop("_detail", [])
        frames = res.pop("_frames", [])
        if adapter.name == "rtmw3d" and frames:
            examples = root / "examples"
            examples.mkdir(exist_ok=True)
            ok = render_overlay(
                video, frames,
                examples / "synthetic_closer_rtmw3d_side_by_side.mp4")
            print("rtmw3d side-by-side:", ok)
        if detail:
            with open(out / f"{adapter.name}_detail.csv", "w",
                      newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(detail[0].keys()))
                w.writeheader()
                w.writerows(detail)
        results.append(res)
        print(json.dumps(res, indent=2))

    summary = {
        "synthetic": True,
        "video": video.name, "width": W, "height": H, "fps": FPS,
        "frames": FRAMES, "view": "rear",
        "ground_truth_shoe_width_median_px": round(gt_width, 1),
        "models": results,
    }
    (out / "synthetic_closer_models.json").write_text(
        json.dumps(summary, indent=2))
    data = root / "results" / "data"
    data.mkdir(parents=True, exist_ok=True)
    rows = []
    for res in results:
        for side in ("left", "right"):
            s = res.get("sides", {}).get(side, {})
            rows.append({
                "model": res["adapter"], "side": side,
                "frames_detected": res.get("frames_detected"),
                "frames_total": FRAMES,
                "detection_pct": res.get("detection_pct"),
                "quality_coverage_pct": s.get("quality_coverage_pct"),
                "median_shoe_width_px": s.get("median_shoe_width_px"),
                "ground_truth_shoe_width_median_px": round(gt_width, 1),
                "angle_mae_vs_truth_deg": s.get("angle_mae_vs_truth_deg"),
                "angle_bias_vs_truth_deg": s.get("angle_bias_vs_truth_deg"),
                "angle_mae_vs_projected_truth_deg":
                    s.get("angle_mae_vs_projected_truth_deg"),
                "angle_correlation_with_truth":
                    s.get("angle_correlation_with_truth"),
                "angle_mae_after_bias_removal_deg":
                    s.get("angle_mae_after_bias_removal_deg"),
                "angle_3d_mae_vs_truth_deg":
                    s.get("angle_3d_mae_vs_truth_deg"),
                "angle_3d_bias_vs_truth_deg":
                    s.get("angle_3d_bias_vs_truth_deg"),
                "angle_3d_sd_deg": s.get("angle_3d_sd_deg"),
                "angle_3d_correlation_with_truth":
                    s.get("angle_3d_correlation_with_truth"),
            })
    with open(data / "synthetic_closer_models.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(out / "ground_truth.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(truth_rows[0].keys()))
        w.writeheader()
        w.writerows(truth_rows)
    print("wrote", out / "synthetic_closer_models.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
