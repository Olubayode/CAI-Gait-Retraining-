"""Measurement-quality gating and uncertainty flags.

The system must say "indeterminate" rather than report a confident wrong
angle: strides failing quality gates are excluded with recorded reasons.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .landmarks import FrameLandmarks, LANDMARKS_PER_SIDE


@dataclass(frozen=True)
class QualityAssessment:
    usable: bool
    score: float  # 0..1
    reasons: tuple[str, ...] = field(default_factory=tuple)


def assess_frame(
    frame: FrameLandmarks,
    side: str,
    min_confidence: float = 0.50,
    max_frame_gap_s: float | None = None,
    previous_timestamp_s: float | None = None,
) -> QualityAssessment:
    """Gate one frame for one side on visibility/confidence/timing."""
    reasons: list[str] = []
    confidences: list[float] = []
    for name in LANDMARKS_PER_SIDE:
        lm = frame.get(f"{side}_{name}")
        confidences.append(lm.confidence)
        if not lm.visible:
            reasons.append(f"{lm.name}_not_visible")
        if lm.confidence < min_confidence:
            reasons.append(f"{lm.name}_low_confidence")
    if (max_frame_gap_s is not None and previous_timestamp_s is not None
            and frame.timestamp_s - previous_timestamp_s > max_frame_gap_s):
        reasons.append("frame_gap")
    score = sum(confidences) / len(confidences) if confidences else 0.0
    return QualityAssessment(usable=not reasons, score=score, reasons=tuple(reasons))


def coverage(assessments: list[QualityAssessment]) -> float:
    """Fraction of strides/frames usable; a required validation metric."""
    if not assessments:
        return 0.0
    return sum(1 for a in assessments if a.usable) / len(assessments)
