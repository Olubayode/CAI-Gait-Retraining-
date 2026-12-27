"""Synthetic closer-range data with known ground-truth inversion.

The available lab videos were recorded from across the room, so the shoe
spans only ~10-25 px.  This module generates synthetic posterior-view
landmark trajectories at a *closer* camera distance (shoe spanning
~120 px, as a phone behind the treadmill would see) with known
frontal-plane inversion angles, then checks that the geometry pipeline
recovers those angles under landmark noise.  It validates the maths and
quantifies how pixel noise maps to angle error at different ranges; it
does **not** validate any pose model against real anatomy.

Everything here is synthetic and labelled as such in outputs.
"""
from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass

from .geometry import frontal_plane_angle_deg
from .landmarks import FrameLandmarks, Landmark


@dataclass(frozen=True)
class SyntheticConfig:
    """Posterior-view geometry in image pixels (y down)."""

    image_width: int = 1280
    image_height: int = 720
    # Half the big-toe/small-toe separation; 60 px => 120 px shoe width,
    # roughly a phone 1.5-2 m behind the treadmill at 1080p.
    foot_half_width_px: float = 60.0
    shank_length_px: float = 320.0
    ankle_y_px: float = 560.0
    left_ankle_x_px: float = 520.0
    right_ankle_x_px: float = 760.0
    fps: float = 60.0


def synthetic_frame(
    frame_index: int,
    left_inversion_deg: float,
    right_inversion_deg: float,
    shank_tilt_deg: float = 0.0,
    config: SyntheticConfig | None = None,
    noise_px: float = 0.0,
    rng: random.Random | None = None,
) -> FrameLandmarks:
    """One synthetic frame with exactly known inversion per side.

    Inversion rotates the transverse foot line so the medial border
    (big toe) rises; the shank is tilted by ``shank_tilt_deg`` toward
    the medial direction of each side.  ``frontal_plane_angle_deg``
    should recover the input angles (up to ``noise_px`` jitter).
    """
    cfg = config or SyntheticConfig()
    rng = rng or random.Random(0)
    landmarks: list[Landmark] = []
    for side, ankle_x, inversion in (
        ("left", cfg.left_ankle_x_px, left_inversion_deg),
        ("right", cfg.right_ankle_x_px, right_inversion_deg),
    ):
        # Posterior view: left foot's medial side faces image-right,
        # right foot's medial side faces image-left.
        medial = 1.0 if side == "left" else -1.0
        ankle = (ankle_x, cfg.ankle_y_px)
        tilt = math.radians(shank_tilt_deg)
        knee = (ankle_x + medial * math.sin(tilt) * cfg.shank_length_px,
                cfg.ankle_y_px - math.cos(tilt) * cfg.shank_length_px)
        # Foot transverse line at ankle height + 55 px (sole), rotated by
        # inversion around the foot centre; medial side rises (y down).
        centre = (ankle_x, cfg.ankle_y_px + 55.0)
        # Inversion is shoe-relative-to-shank, so the foot line's absolute
        # tilt is inversion plus the shank tilt.
        inv = math.radians(inversion + shank_tilt_deg)
        # Direction lateral->medial in image coords.
        direction = (medial * math.cos(inv), -math.sin(inv))
        big_toe = (centre[0] + direction[0] * cfg.foot_half_width_px,
                   centre[1] + direction[1] * cfg.foot_half_width_px)
        small_toe = (centre[0] - direction[0] * cfg.foot_half_width_px,
                     centre[1] - direction[1] * cfg.foot_half_width_px)
        heel = (centre[0], centre[1] - 18.0)
        for part, (x, y) in (("knee", knee), ("ankle", ankle), ("heel", heel),
                             ("big_toe", big_toe), ("small_toe", small_toe)):
            if noise_px > 0:
                x += rng.gauss(0.0, noise_px)
                y += rng.gauss(0.0, noise_px)
            landmarks.append(Landmark(name=f"{side}_{part}", x=x, y=y,
                                      confidence=1.0, visible=True))
    return FrameLandmarks(frame_index=frame_index,
                          timestamp_s=frame_index / cfg.fps,
                          landmarks=tuple(landmarks), source="synthetic")


def recover_inversion_deg(frame: FrameLandmarks, side: str,
                          image_height: int = 720) -> float:
    """Run the production geometry on one synthetic frame."""
    pts = frame.side_points(side)
    def up(name: str) -> tuple[float, float]:
        lm = pts[name]
        return (lm.x, image_height - lm.y)
    return frontal_plane_angle_deg(
        shank_proximal=up("knee"), shank_distal=up("ankle"),
        foot_lateral=up("small_toe"), foot_medial=up("big_toe"))


def synthetic_recovery_experiment(
    noise_levels_px: tuple[float, ...] = (0.0, 1.0, 2.0, 4.0),
    foot_half_widths_px: tuple[float, ...] = (8.0, 15.0, 30.0, 60.0),
    n_frames: int = 600,
    seed: int = 7,
) -> list[dict]:
    """Angle-recovery error vs landmark noise and shoe size in pixels.

    ``foot_half_width_px`` 8-15 px mimics the across-the-room lab
    videos; 60 px mimics a closer phone.  Ground truth inversion varies
    sinusoidally between -4 and +12 degrees over each gait cycle.
    """
    results: list[dict] = []
    for half_width in foot_half_widths_px:
        for noise in noise_levels_px:
            rng = random.Random(seed)
            cfg = SyntheticConfig(foot_half_width_px=half_width)
            errors: list[float] = []
            for i in range(n_frames):
                phase = 2 * math.pi * (i % 60) / 60.0
                truth = 4.0 + 8.0 * math.sin(phase)
                frame = synthetic_frame(i, truth, truth,
                                        shank_tilt_deg=3.0 * math.sin(phase),
                                        config=cfg, noise_px=noise, rng=rng)
                for side in ("left", "right"):
                    recovered = recover_inversion_deg(frame, side, cfg.image_height)
                    errors.append(recovered - truth)
            results.append({
                "synthetic": True,
                "foot_width_px": 2 * half_width,
                "noise_px": noise,
                "n": len(errors),
                "bias_deg": round(statistics.mean(errors), 3),
                "mae_deg": round(statistics.mean(abs(e) for e in errors), 3),
                "rmse_deg": round(math.sqrt(statistics.mean(e * e for e in errors)), 3),
                "p95_abs_deg": round(
                    sorted(abs(e) for e in errors)[int(0.95 * len(errors))], 3),
            })
    return results
