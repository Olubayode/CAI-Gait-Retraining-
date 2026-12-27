"""Baseline-vs-cue comparison with a measurement-noise (MDC) band.

There is no universal inversion cutoff: change is judged against the
individual's own baseline and the measurement noise.  Differences inside
the noise band are reported as within-noise/indeterminate, never as a
training success or failure.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import dataclass


@dataclass(frozen=True)
class ComparisonResult:
    baseline_mean_deg: float
    cue_mean_deg: float
    difference_deg: float  # cue - baseline; negative = less inversion
    mdc95_deg: float
    verdict: str  # reduced_inversion | increased_inversion | within_noise | indeterminate
    n_baseline: int
    n_cue: int
    reason: str = ""


def _sem(values: list[float]) -> float:
    if len(values) < 2:
        return float("inf")
    return statistics.stdev(values) / math.sqrt(len(values))


def compare_baseline_cue(
    baseline_angles_deg: list[float],
    cue_angles_deg: list[float],
    min_strides: int = 5,
    mdc95_deg: float | None = None,
) -> ComparisonResult:
    """Compare mean angle at initial contact, baseline vs cued walking.

    ``mdc95_deg`` may be supplied from a repeatability study; otherwise it
    is estimated from within-condition stride variability (standard error
    of the difference), which is a placeholder until test-retest data
    exist.
    """
    n_b, n_c = len(baseline_angles_deg), len(cue_angles_deg)
    mean_b = statistics.fmean(baseline_angles_deg) if n_b else float("nan")
    mean_c = statistics.fmean(cue_angles_deg) if n_c else float("nan")
    diff = mean_c - mean_b
    if mdc95_deg is None:
        sem_diff = math.sqrt(_sem(baseline_angles_deg) ** 2 + _sem(cue_angles_deg) ** 2)
        mdc = 1.96 * sem_diff
    else:
        mdc = mdc95_deg
    if n_b < min_strides or n_c < min_strides:
        return ComparisonResult(mean_b, mean_c, diff, mdc, "indeterminate",
                                n_b, n_c, f"fewer than {min_strides} usable strides")
    if diff < -mdc:
        verdict = "reduced_inversion"
    elif diff > mdc:
        verdict = "increased_inversion"
    else:
        verdict = "within_noise"
    return ComparisonResult(mean_b, mean_c, diff, mdc, verdict, n_b, n_c)
