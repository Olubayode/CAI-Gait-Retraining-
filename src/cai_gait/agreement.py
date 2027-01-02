"""Paired agreement statistics for validation against a lab reference.

This module is ready *before* paired Vicon/Bertec/MotionMonitor data
exist, and it is deliberately safe in that state: with no, empty, or
insufficient paired data it returns a ``pending_validation`` report
instead of raising, so the normal prototype pipeline (models, graphs,
CSVs, phone app) is completely unaffected.  Once paired per-stride
angles are available -- phone value and reference value for the same
stride, same leg, same initial-contact moment, same sign convention --
the same function returns the full agreement report.

Reported quantities (all angles in degrees):

- **ICC(2,1)** -- two-way random-effects, absolute-agreement,
  single-measure intraclass correlation (Shrout & Fleiss), with a 95%
  confidence interval (McGraw & Wong F-based interval).
- **Bias** -- mean(phone - reference); systematic offset.
- **MAE / RMSE** -- mean / root-mean-square absolute error in degrees.
- **Bland-Altman limits of agreement** -- bias +/- 1.96 * SD of the
  differences.
- **SEM** -- standard error of measurement for agreement, including
  the between-system (rater) variance component.
- **MDC95** -- minimal detectable change at 95% confidence,
  ``1.96 * sqrt(2) * SEM``.
- **n / coverage** -- usable paired strides and their share of the
  strides attempted.

ICC alone can look good while individual-stride error in degrees is
still too large, so it is always reported alongside bias, MAE/RMSE,
limits of agreement, and MDC95 -- never on its own.

Standard library only.
"""
from __future__ import annotations

import math
import statistics
from dataclasses import asdict, dataclass
from typing import Iterable, Optional, Sequence

#: Minimum paired strides before agreement statistics are reported.
#: Below this the report stays in the pending state rather than
#: presenting unstable numbers as results.
DEFAULT_MIN_PAIRS = 3


@dataclass(frozen=True)
class AgreementReport:
    """Agreement between phone angles and a laboratory reference.

    ``status`` is ``"ok"`` when statistics were computed and
    ``"pending_validation"`` when there is not yet enough paired
    data; in the pending state every statistic is ``None`` and
    ``reason`` explains what is missing.  Pending is a normal,
    expected state before paired lab validation -- not an error.
    """

    status: str  # "ok" | "pending_validation"
    n: int  # usable paired strides
    coverage: Optional[float]  # n / strides attempted, 0..1
    icc: Optional[float] = None
    icc_ci95_low: Optional[float] = None
    icc_ci95_high: Optional[float] = None
    bias_deg: Optional[float] = None
    mae_deg: Optional[float] = None
    rmse_deg: Optional[float] = None
    loa_low_deg: Optional[float] = None
    loa_high_deg: Optional[float] = None
    sem_deg: Optional[float] = None
    mdc95_deg: Optional[float] = None
    reason: str = ""

    def as_dict(self) -> dict:
        """Plain-dict form, ready for JSON/CSV/report embedding."""
        return asdict(self)


def _clean_pairs(
    phone_angles: Optional[Iterable],
    reference_angles: Optional[Iterable],
) -> tuple[list[tuple[float, float]], int]:
    """Pair values by position, dropping missing/non-finite entries.

    Returns ``(pairs, attempted)`` where ``attempted`` counts the
    stride slots presented (the longer of the two inputs), so
    coverage honestly reflects dropped/unpaired strides.
    """
    phone = list(phone_angles) if phone_angles is not None else []
    reference = list(reference_angles) if reference_angles is not None else []
    attempted = max(len(phone), len(reference))
    pairs: list[tuple[float, float]] = []
    for p, r in zip(phone, reference):
        try:
            pf, rf = float(p), float(r)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        if math.isfinite(pf) and math.isfinite(rf):
            pairs.append((pf, rf))
    return pairs, attempted


def _pending(n: int, attempted: int, reason: str) -> AgreementReport:
    coverage = (n / attempted) if attempted else None
    return AgreementReport(
        status="pending_validation",
        n=n,
        coverage=coverage,
        reason=reason,
    )


# --- F-distribution quantile (stdlib only, via incomplete beta) ---

def _betacf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function."""
    max_iter, eps, fpmin = 200, 3e-14, 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _regularized_beta(x: float, a: float, b: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    bt = math.exp(
        math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
        + a * math.log(x) + b * math.log1p(-x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _f_cdf(f: float, df1: float, df2: float) -> float:
    if f <= 0.0:
        return 0.0
    x = (df1 * f) / (df1 * f + df2)
    return _regularized_beta(x, df1 / 2.0, df2 / 2.0)


def _f_ppf(p: float, df1: float, df2: float) -> float:
    """Inverse F CDF by bisection (monotonic, robust, stdlib only)."""
    lo, hi = 0.0, 1.0
    while _f_cdf(hi, df1, df2) < p:
        hi *= 2.0
        if hi > 1e12:  # pragma: no cover - defensive
            break
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _f_cdf(mid, df1, df2) < p:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _icc_2_1(pairs: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    """ICC(2,1) absolute agreement, its 95% CI, and SEM (degrees).

    Two-way random-effects ANOVA with k = 2 systems (phone,
    reference) over n strides.  Returns ``(icc, ci_low, ci_high,
    sem_deg)``.
    """
    n = len(pairs)
    k = 2
    stride_means = [(p + r) / 2.0 for p, r in pairs]
    system_means = [statistics.fmean([p for p, _ in pairs]),
                    statistics.fmean([r for _, r in pairs])]
    grand = statistics.fmean(stride_means)

    ss_between = k * sum((m - grand) ** 2 for m in stride_means)
    ss_system = n * sum((m - grand) ** 2 for m in system_means)
    ss_total = sum((v - grand) ** 2 for pair in pairs for v in pair)
    ss_error = max(ss_total - ss_between - ss_system, 0.0)

    bms = ss_between / (n - 1) if n > 1 else 0.0
    jms = ss_system / (k - 1)
    ems = ss_error / ((n - 1) * (k - 1)) if n > 1 else 0.0

    # SEM for agreement includes the between-system variance
    # component, so a constant bias still counts as measurement
    # error even when the residual (EMS) is zero.
    var_system = max((jms - ems) / n, 0.0)
    sem = math.sqrt(var_system + ems)
    if sem < 1e-6:  # float round-off on perfect agreement
        sem = 0.0

    denom = bms + (k - 1) * ems + (k / n) * (jms - ems)
    if denom <= 0.0:
        # No variation anywhere: every paired value identical.
        # Agreement is perfect but ICC is formally undefined;
        # report 1.0 with a degenerate interval rather than nan.
        return 1.0, 1.0, 1.0, sem
    icc = (bms - ems) / denom

    if ems <= 1e-12:  # zero residual, allowing float round-off
        # Zero residual: the F-based interval degenerates to the
        # point estimate (perfect agreement, or a perfectly
        # constant bias).
        return icc, icc, icc, sem

    # McGraw & Wong F-based interval for absolute agreement.
    f_stat = bms / ems
    df1, df2 = n - 1, (n - 1) * (k - 1)
    f_low = f_stat / _f_ppf(0.975, df1, df2)
    f_high = f_stat * _f_ppf(0.975, df2, df1)
    spread = k * jms + (k * n - k - n) * ems
    ci_low = n * (bms - f_low * ems) / (f_low * spread + n * bms)
    ci_high = n * (f_high * bms - ems) / (spread + n * f_high * bms)
    ci_low = max(min(ci_low, 1.0), -1.0)
    ci_high = max(min(ci_high, 1.0), -1.0)
    if ci_low > ci_high:  # pragma: no cover - defensive ordering
        ci_low, ci_high = ci_high, ci_low
    return icc, ci_low, ci_high, sem


def agreement_report(
    phone_angles: Optional[Sequence] = None,
    reference_angles: Optional[Sequence] = None,
    *,
    min_pairs: int = DEFAULT_MIN_PAIRS,
    total_strides: Optional[int] = None,
) -> AgreementReport:
    """Agreement report for paired phone vs. reference angles.

    Parameters
    ----------
    phone_angles, reference_angles:
        Per-stride angles in degrees, paired by position (same
        stride, same leg, same event).  ``None`` entries and
        non-finite values are dropped and counted against coverage.
        Either argument may be ``None``/empty before validation
        data exist.
    min_pairs:
        Minimum usable pairs before statistics are reported.
    total_strides:
        Strides attempted, for coverage, when it differs from the
        number of slots presented (e.g. gate-rejected strides that
        never produced a phone value).

    Never raises for missing/insufficient data: it returns a
    ``pending_validation`` report instead.
    """
    pairs, attempted = _clean_pairs(phone_angles, reference_angles)
    if total_strides is not None:
        attempted = max(attempted, int(total_strides))
    n = len(pairs)

    if n == 0:
        return _pending(
            n, attempted,
            "no paired phone/reference strides yet; agreement "
            "statistics are pending paired lab validation",
        )
    if n < max(min_pairs, 2):
        return _pending(
            n, attempted,
            f"only {n} usable paired stride(s); at least "
            f"{max(min_pairs, 2)} are required before agreement "
            "statistics are reported",
        )

    diffs = [p - r for p, r in pairs]
    bias = statistics.fmean(diffs)
    mae = statistics.fmean(abs(d) for d in diffs)
    rmse = math.sqrt(statistics.fmean(d * d for d in diffs))
    sd_diff = statistics.stdev(diffs) if n > 1 else 0.0
    icc, ci_low, ci_high, sem = _icc_2_1(pairs)

    return AgreementReport(
        status="ok",
        n=n,
        coverage=(n / attempted) if attempted else None,
        icc=icc,
        icc_ci95_low=ci_low,
        icc_ci95_high=ci_high,
        bias_deg=bias,
        mae_deg=mae,
        rmse_deg=rmse,
        loa_low_deg=bias - 1.96 * sd_diff,
        loa_high_deg=bias + 1.96 * sd_diff,
        sem_deg=sem,
        mdc95_deg=1.96 * math.sqrt(2.0) * sem,
        reason="",
    )
