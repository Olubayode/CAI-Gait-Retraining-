"""Landmark schema shared by every pose adapter.

All capture approaches (2D, monocular 3D, multi-camera triangulation) emit
the same landmark names so downstream biomechanics code never changes when
the camera configuration does.
"""
from __future__ import annotations

from dataclasses import dataclass

SIDES = ("left", "right")
LANDMARKS_PER_SIDE = ("knee", "ankle", "heel", "big_toe", "small_toe")
# Medial/lateral foot points used for the frontal-plane shoe angle.
MEDIAL_LANDMARK = "big_toe"
LATERAL_LANDMARK = "small_toe"


def landmark_names() -> tuple[str, ...]:
    return tuple(f"{side}_{name}" for side in SIDES for name in LANDMARKS_PER_SIDE)


@dataclass(frozen=True)
class Landmark:
    """One estimated landmark. Coordinates are adapter-defined but must be
    documented in the run manifest (image pixels, normalized, or metres)."""

    name: str
    x: float
    y: float
    z: float | None = None
    confidence: float = 1.0
    visible: bool = True

    def __post_init__(self) -> None:
        if self.name not in landmark_names():
            raise ValueError(f"unknown landmark: {self.name}")
        if not 0.0 <= self.confidence <= 1.0:
            raise ValueError("confidence must be in [0, 1]")

    @property
    def is_3d(self) -> bool:
        return self.z is not None


@dataclass(frozen=True)
class FrameLandmarks:
    """All landmarks estimated for one video frame.

    ``metres_per_px`` is set by monocular-3D adapters whose x/y are image
    pixels but whose z is in metres, so 3D geometry can place x/y/z in a
    common metric frame (documented scale assumption, not calibration).
    """

    frame_index: int
    timestamp_s: float
    landmarks: tuple[Landmark, ...]
    source: str = "unknown"
    metres_per_px: float | None = None

    def get(self, name: str) -> Landmark:
        for lm in self.landmarks:
            if lm.name == name:
                return lm
        raise KeyError(f"landmark {name} missing in frame {self.frame_index}")

    def side_points(self, side: str) -> dict[str, Landmark]:
        if side not in SIDES:
            raise ValueError(f"side must be one of {SIDES}")
        return {name: self.get(f"{side}_{name}") for name in LANDMARKS_PER_SIDE}
