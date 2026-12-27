#!/usr/bin/env python3
"""Generate clearly-labelled synthetic closer-range gait data.

Writes synthetic landmark trajectories with known ground-truth inversion,
a recovery-error table (noise x shoe width), and — if OpenCV is available
— a rendered synthetic posterior-view clip showing shank/foot lines
rotating through known angles.  Synthetic data validates the geometry
pipeline; it does not validate pose models against real anatomy.

    python scripts/make_synthetic.py --out outputs/synthetic
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cai_gait.synthetic import (
    SyntheticConfig,
    recover_inversion_deg,
    synthetic_frame,
    synthetic_recovery_experiment,
)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="outputs/synthetic")
    ap.add_argument("--frames", type=int, default=360)
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    cfg = SyntheticConfig()  # closer phone: 120 px shoe width
    rows = []
    frames = []
    for i in range(args.frames):
        phase = 2 * math.pi * (i % 60) / 60.0
        truth = 4.0 + 8.0 * math.sin(phase)
        frame = synthetic_frame(i, truth, truth,
                                shank_tilt_deg=3.0 * math.sin(phase), config=cfg)
        frames.append((frame, truth))
        for side in ("left", "right"):
            rows.append({
                "frame_index": i, "timestamp_s": round(frame.timestamp_s, 4),
                "side": side, "ground_truth_inversion_deg": round(truth, 3),
                "recovered_inversion_deg": round(
                    recover_inversion_deg(frame, side, cfg.image_height), 3),
                "synthetic": True,
            })
    with open(out / "synthetic_landmarks_ground_truth.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    recovery = synthetic_recovery_experiment()
    (out / "synthetic_recovery.json").write_text(json.dumps(recovery, indent=2))

    try:
        import cv2
        import numpy as np
    except ImportError:
        print("OpenCV unavailable; skipped synthetic clip render")
        return 0
    writer = cv2.VideoWriter(str(out / "synthetic_closer_view.mp4"),
                             cv2.VideoWriter_fourcc(*"mp4v"), 30,
                             (cfg.image_width, cfg.image_height))
    for frame, truth in frames[::2]:
        canvas = np.full((cfg.image_height, cfg.image_width, 3), 245, np.uint8)
        cv2.rectangle(canvas, (0, 640), (cfg.image_width, 720), (60, 60, 60), -1)
        for side, colour in (("left", (0, 140, 255)), ("right", (0, 180, 0))):
            pts = frame.side_points(side)

            def p(name):
                lm = pts[name]
                return (int(lm.x), int(lm.y))

            cv2.line(canvas, p("knee"), p("ankle"), colour, 14)
            cv2.line(canvas, p("small_toe"), p("big_toe"), colour, 18)
            cv2.line(canvas, p("ankle"), p("heel"), colour, 8)
            for part in ("knee", "ankle", "heel", "big_toe", "small_toe"):
                cv2.circle(canvas, p(part), 7, (0, 0, 0), -1)
        cv2.putText(canvas, f"SYNTHETIC closer view  inversion={truth:+.1f} deg",
                    (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 0), 2,
                    cv2.LINE_AA)
        writer.write(canvas)
    writer.release()
    print(f"wrote synthetic dataset to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
