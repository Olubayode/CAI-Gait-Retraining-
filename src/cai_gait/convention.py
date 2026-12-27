"""Configurable measurement convention.

The convention is data, not hard-coded logic, so it can be aligned with a
laboratory motion-capture configuration (sign, calibration, rotation
sequence, force threshold) without rebuilding the pipeline.  Raw,
unconverted angles should always be preserved alongside converted values.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

VALID_SEQUENCES = ("XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX")


@dataclass(frozen=True)
class Convention:
    """Measurement-convention settings (provisional defaults).

    Defaults are working assumptions to be confirmed against the laboratory
    reference configuration before formal validation:
    inversion positive, eversion negative, whole shoe relative to shank,
    static standing calibration, 20 N force threshold, degrees.
    """

    name: str = "provisional-v1"
    inversion_positive: bool = True
    segment_definition: str = "whole_shoe_relative_to_shank"
    calibration: str = "static_standing_reference"
    rotation_sequence: str = "XYZ"
    frontal_axis: str = "X"
    force_threshold_n: float = 20.0
    unit: str = "degrees"
    calibration_offset_deg: float = 0.0
    notes: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.rotation_sequence not in VALID_SEQUENCES:
            raise ValueError(f"rotation_sequence must be one of {VALID_SEQUENCES}")
        if self.frontal_axis not in "XYZ" or len(self.frontal_axis) != 1:
            raise ValueError("frontal_axis must be X, Y or Z")
        if self.force_threshold_n <= 0:
            raise ValueError("force_threshold_n must be positive")
        if self.unit != "degrees":
            raise ValueError("only degrees are supported in this prototype")

    @property
    def sign(self) -> float:
        """Multiplier converting internal inversion-positive angles."""
        return 1.0 if self.inversion_positive else -1.0

    def convert_angle_deg(self, internal_inversion_positive_deg: float) -> float:
        """Apply calibration offset and sign convention to an angle."""
        return self.sign * (internal_inversion_positive_deg - self.calibration_offset_deg)

    def to_dict(self) -> dict:
        data = asdict(self)
        data["notes"] = list(self.notes)
        return data


def load_convention(path: str | Path | None = None) -> Convention:
    """Load a convention from JSON, or return provisional defaults."""
    if path is None:
        return Convention()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if "notes" in data:
        data["notes"] = tuple(data["notes"])
    return Convention(**data)
