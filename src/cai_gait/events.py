"""Gait-event detection.

Reference events come from force data (initial contact when vertical force
crosses the configurable threshold, provisionally 20 N).  A kinematic proxy
is provided for phone-only recordings; it must be validated against the
force reference and its timing error reported in frames/milliseconds.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GaitEvent:
    kind: str  # "initial_contact" | "toe_off"
    timestamp_s: float
    index: int
    source: str  # "force_threshold" | "kinematic_proxy"


def force_events(
    timestamps_s: list[float],
    vertical_force_n: list[float],
    threshold_n: float = 20.0,
    refractory_s: float = 0.30,
) -> list[GaitEvent]:
    """Detect initial contacts (rising crossing) and toe-offs (falling).

    Linear interpolation between samples estimates the crossing time.
    A refractory period suppresses double detections from force noise.
    """
    if len(timestamps_s) != len(vertical_force_n):
        raise ValueError("timestamps and force must have equal length")
    if threshold_n <= 0:
        raise ValueError("threshold_n must be positive")
    events: list[GaitEvent] = []
    in_contact = bool(vertical_force_n) and vertical_force_n[0] >= threshold_n
    last_event_t = -refractory_s
    for i in range(1, len(timestamps_s)):
        prev, cur = vertical_force_n[i - 1], vertical_force_n[i]
        rising = prev < threshold_n <= cur
        falling = prev >= threshold_n > cur
        if not (rising or falling):
            continue
        if rising and in_contact:
            continue
        if falling and not in_contact:
            continue
        span = cur - prev
        frac = 0.0 if span == 0 else (threshold_n - prev) / span
        t = timestamps_s[i - 1] + frac * (timestamps_s[i] - timestamps_s[i - 1])
        if t - last_event_t < refractory_s:
            continue
        events.append(GaitEvent(
            kind="initial_contact" if rising else "toe_off",
            timestamp_s=t, index=i, source="force_threshold"))
        in_contact = rising
        last_event_t = t
    return events


def kinematic_initial_contacts(
    timestamps_s: list[float],
    heel_height: list[float],
    min_stride_s: float = 0.60,
) -> list[GaitEvent]:
    """Proxy initial contacts at local minima of heel height.

    Deliberately simple baseline; replace/validate against force events.
    Heights may be in any consistent unit with larger = higher.
    """
    if len(timestamps_s) != len(heel_height):
        raise ValueError("timestamps and heel_height must have equal length")
    events: list[GaitEvent] = []
    last_t = -min_stride_s
    for i in range(1, len(heel_height) - 1):
        if heel_height[i] <= heel_height[i - 1] and heel_height[i] < heel_height[i + 1]:
            if timestamps_s[i] - last_t >= min_stride_s:
                events.append(GaitEvent("initial_contact", timestamps_s[i], i,
                                        "kinematic_proxy"))
                last_t = timestamps_s[i]
    return events
