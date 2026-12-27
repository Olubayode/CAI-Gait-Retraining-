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


# --- Synthetic multi-position (camera view) validation ---------------------
# A simple 3D lower-leg/shoe model with known inversion, projected into
# virtual phone cameras at different positions around the treadmill.
# This validates geometry / view sensitivity of the projected-angle
# pipeline per camera position. It does NOT validate any pose model
# against real anatomy, and synthetic "validation" never substitutes for
# per-view validation against the laboratory reference with real data.

#: Representative camera positions: name -> azimuth in degrees from rear
#: (0 = directly behind, 90 = side, 180 = directly in front).
SYNTHETIC_VIEWS: dict[str, float] = {
    "rear": 0.0,
    "rear-oblique-right": 45.0,
    "side-right": 90.0,
    "front-oblique-right": 135.0,
    "front": 180.0,
}

Vec3 = tuple[float, float, float]


@dataclass(frozen=True)
class SyntheticViewConfig:
    image_width: int = 1280
    image_height: int = 720
    fps: float = 30.0
    camera_distance_m: float = 2.0
    camera_height_m: float = 0.35  # roughly knee height
    look_at_m: Vec3 = (0.0, 0.32, 0.0)
    focal_px: float = 1600.0
    noise_px: float = 1.5
    #: Projected big/small-toe separation below this is not measurable.
    min_shoe_width_px: float = 25.0


def _roll(point: Vec3, centre: Vec3, medial_sign: float,
          inversion_deg: float) -> Vec3:
    """Roll a shoe point about the foot long axis (z) by inversion.

    Positive inversion raises the medial border. ``medial_sign`` is +1
    when the medial direction is +x (left foot here), -1 for right.
    """
    dx, dy = point[0] - centre[0], point[1] - centre[1]
    t = math.radians(inversion_deg)
    return (centre[0] + dx * math.cos(t) - medial_sign * dy * math.sin(t),
            centre[1] + dy * math.cos(t) + medial_sign * dx * math.sin(t),
            point[2])


def synthetic_3d_frame(phase: float,
                       truth_override_deg: float | None = None) -> dict[str, dict[str, Vec3]]:
    """3D landmarks (metres) for both legs at gait ``phase`` (radians).

    World axes: x = participant's right-to-left image direction in rear
    view (left foot at -x), y = up, z = walking direction (participant
    faces +z, away from a rear camera). Ground-truth inversion per side
    is returned by :func:`synthetic_truth_deg`.
    """
    legs: dict[str, dict[str, Vec3]] = {}
    for side, hip_x, medial, offset in (
            ("left", -0.11, 1.0, 0.0), ("right", 0.11, -1.0, math.pi)):
        p = phase + offset
        swing = math.sin(p)              # +1 leg forward
        lift = max(0.0, math.sin(p + 0.6)) ** 2  # swing-phase foot lift
        ankle = (hip_x, 0.10 + 0.07 * lift, 0.28 * swing)
        knee = (hip_x + 0.01 * math.sin(p), 0.50 + 0.02 * lift,
                0.24 * swing + 0.03 * lift)
        centre = (hip_x, 0.045 + 0.07 * lift, ankle[2] + 0.06)
        truth = (truth_override_deg if truth_override_deg is not None
                 else synthetic_truth_deg(phase, side))
        pitch = math.radians(4.0 * math.sin(p + 1.2))  # dorsi/plantarflexion
        raw = {
            "heel": (hip_x, centre[1] + 0.01, centre[2] - 0.11),
            "big_toe": (hip_x + medial * 0.045, centre[1] - 0.02,
                        centre[2] + 0.1255),
            "small_toe": (hip_x - medial * 0.045, centre[1] - 0.02,
                          centre[2] + 0.125),
        }
        pts = {"knee": knee, "ankle": ankle}
        for name, pt in raw.items():
            # Pitch about the transverse (x) axis through the centre,
            # then inversion roll about the long (z) axis.
            dy, dz = pt[1] - centre[1], pt[2] - centre[2]
            pitched = (pt[0],
                       centre[1] + dy * math.cos(pitch) - dz * math.sin(pitch),
                       centre[2] + dy * math.sin(pitch) + dz * math.cos(pitch))
            pts[name] = _roll(pitched, centre, medial, truth)
        legs[side] = pts
    return legs


def synthetic_truth_deg(phase: float, side: str) -> float:
    """Known ground-truth inversion: varies -4..+12 deg over the cycle."""
    offset = 0.0 if side == "left" else math.pi
    return 4.0 + 8.0 * math.sin(phase + offset + 0.9)


def _camera_basis(azimuth_deg: float, cfg: SyntheticViewConfig):
    az = math.radians(azimuth_deg)
    # Rear camera sits at -z; azimuth rotates it around the participant.
    cam = (cfg.camera_distance_m * math.sin(az), cfg.camera_height_m,
           -cfg.camera_distance_m * math.cos(az))
    fwd = tuple(cfg.look_at_m[i] - cam[i] for i in range(3))
    n = math.sqrt(sum(v * v for v in fwd))
    fwd = tuple(v / n for v in fwd)
    # Image-right = up_world x fwd (rear view: participant's left foot
    # appears on image-left); image-up = fwd x right.
    right = (fwd[2], 0.0, -fwd[0])
    rn = math.sqrt(right[0] ** 2 + right[2] ** 2) or 1.0
    right = (right[0] / rn, 0.0, right[2] / rn)
    up = (fwd[1] * right[2] - fwd[2] * right[1],
          fwd[2] * right[0] - fwd[0] * right[2],
          fwd[0] * right[1] - fwd[1] * right[0])
    return cam, right, up, fwd


def project_point(point: Vec3, azimuth_deg: float,
                  cfg: SyntheticViewConfig) -> tuple[float, float, float]:
    """Perspective-project a 3D point; returns (x_px, y_px, depth_m)."""
    cam, right, up, fwd = _camera_basis(azimuth_deg, cfg)
    d = tuple(point[i] - cam[i] for i in range(3))
    depth = sum(d[i] * fwd[i] for i in range(3))
    x = cfg.image_width / 2 + cfg.focal_px * sum(
        d[i] * right[i] for i in range(3)) / depth
    y = cfg.image_height / 2 - cfg.focal_px * sum(
        d[i] * up[i] for i in range(3)) / depth
    return x, y, depth


def synthetic_view_frame(frame_index: int, phase: float, view: str,
                         cfg: SyntheticViewConfig | None = None,
                         noise_px: float | None = None,
                         rng: random.Random | None = None,
                         truth_override_deg: float | None = None) -> FrameLandmarks:
    """Project the synthetic 3D walker into one camera ``view``."""
    cfg = cfg or SyntheticViewConfig()
    if view not in SYNTHETIC_VIEWS:
        raise ValueError(f"unknown synthetic view {view!r}; "
                         f"choose one of {', '.join(SYNTHETIC_VIEWS)}")
    noise = cfg.noise_px if noise_px is None else noise_px
    rng = rng or random.Random(0)
    legs = synthetic_3d_frame(phase, truth_override_deg)
    landmarks: list[Landmark] = []
    for side in ("left", "right"):
        for part, pt in legs[side].items():
            x, y, depth = project_point(pt, SYNTHETIC_VIEWS[view], cfg)
            if noise > 0:
                x += rng.gauss(0.0, noise)
                y += rng.gauss(0.0, noise)
            # Farther landmarks are slightly less confident (occlusion proxy).
            conf = max(0.55, min(0.98, 1.15 - 0.12 * depth))
            landmarks.append(Landmark(name=f"{side}_{part}", x=x, y=y,
                                      confidence=round(conf, 3), visible=True))
    return FrameLandmarks(frame_index=frame_index,
                          timestamp_s=frame_index / cfg.fps,
                          landmarks=tuple(landmarks),
                          source=f"synthetic-{view}")


def synthetic_view_experiment(
    views: tuple[str, ...] = tuple(SYNTHETIC_VIEWS),
    n_frames: int = 600,
    seed: int = 11,
    cfg: SyntheticViewConfig | None = None,
) -> list[dict]:
    """Angle-recovery per camera position vs known ground truth.

    Runs the production projected-angle geometry and quality gating on
    noisy projected landmarks. ``mae_corrected_deg`` applies the simple
    known-azimuth foreshortening correction
    ``atan(tan(angle) * cos(azimuth_from_frontal))`` to show what
    view-specific calibration could recover; the headline MAE is the
    uncorrected production pipeline. Coverage is the fraction of
    side-frames passing quality gating AND the minimum projected
    shoe-width gate.
    """
    from .quality import assess_frame  # local: avoids import cycle risk

    cfg = cfg or SyntheticViewConfig()
    results: list[dict] = []
    for view in views:
        rng = random.Random(seed)
        azimuth = SYNTHETIC_VIEWS[view]
        frontal = min(azimuth, 180.0 - azimuth)  # 0 frontal, 90 side
        errors, corrected, widths = [], [], []
        usable = total = 0
        # Evaluate at initial contact (the production metric), over many
        # strides whose known inversion spans -4..+12 degrees.
        for stride in range(n_frames):
            truth = -4.0 + 16.0 * (stride % 41) / 40.0
            for side, ic_phase in (("left", 1.35), ("right", 1.35 - math.pi)):
                total += 1
                frame = synthetic_view_frame(
                    stride, ic_phase, view, cfg, rng=rng,
                    truth_override_deg=truth)
                pts = frame.side_points(side)
                width = abs(pts["big_toe"].x - pts["small_toe"].x)
                widths.append(width)
                quality = assess_frame(frame, side)
                if not quality.usable or width < cfg.min_shoe_width_px:
                    continue
                usable += 1
                recovered = recover_inversion_deg(frame, side,
                                                  cfg.image_height)
                errors.append(recovered - truth)
                corr = math.degrees(math.atan(
                    math.tan(math.radians(recovered))
                    * math.cos(math.radians(frontal))))
                corrected.append(corr - truth)
        def stats(errs: list[float]) -> tuple[float, float]:
            if not errs:
                return float("nan"), float("nan")
            return (round(statistics.mean(errs), 2),
                    round(statistics.mean(abs(e) for e in errs), 2))
        bias, mae = stats(errors)
        _, mae_corr = stats(corrected)
        results.append({
            "view": view,
            "azimuth_from_rear_deg": azimuth,
            "synthetic": True,
            "noise_px": cfg.noise_px,
            "n_strides_evaluated": total,
            "coverage_pct": round(100.0 * usable / total, 1) if total else 0.0,
            "median_shoe_width_px": round(statistics.median(widths), 1),
            "bias_deg": bias,
            "mae_deg": mae,
            "mae_azimuth_corrected_deg": mae_corr,
        })
    return results
