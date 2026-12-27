"""Camera view (phone position) selection and guidance.

The pipeline *accepts and records* any of these phone positions. That
does NOT mean every position is equally accurate or validated:
posterior (rear) is the primary view for lab validation, and each
other view needs its own validation against the laboratory reference
before its angles are trusted.
"""
from __future__ import annotations

CAMERA_VIEWS = (
    "rear",
    "rear-oblique-left",
    "rear-oblique-right",
    "front",
    "front-oblique-left",
    "front-oblique-right",
    "side-left",
    "side-right",
)

DEFAULT_VIEW = "rear"

VIEW_GUIDANCE: dict[str, str] = {
    "rear": (
        "Primary view for lab validation: frontal plane of shank/shoe, "
        "no face captured, matches lab layout (participant faces the "
        "projection screen). Far foot can be occluded."
    ),
    "rear-oblique-left": (
        "Frontal plane plus depth cues, less far-foot occlusion. "
        "Projected angle needs view-specific calibration/validation."
    ),
    "rear-oblique-right": (
        "Frontal plane plus depth cues, less far-foot occlusion. "
        "Projected angle needs view-specific calibration/validation."
    ),
    "front": (
        "Frontal plane, but captures the face (privacy) and the "
        "projection screen occludes the legs in the lab. Needs its "
        "own validation before angle claims."
    ),
    "front-oblique-left": (
        "Frontal plane plus depth cues; face/privacy and possible "
        "screen occlusion in the lab. Needs its own validation."
    ),
    "front-oblique-right": (
        "Frontal plane plus depth cues; face/privacy and possible "
        "screen occlusion in the lab. Needs its own validation."
    ),
    "side-left": (
        "Sagittal view: good for gait timing and "
        "dorsiflexion/plantarflexion, WEAK for inversion roll — roll "
        "is nearly invisible from the side. Do not trust inversion "
        "angles from this view without dedicated validation."
    ),
    "side-right": (
        "Sagittal view: good for gait timing and "
        "dorsiflexion/plantarflexion, WEAK for inversion roll — roll "
        "is nearly invisible from the side. Do not trust inversion "
        "angles from this view without dedicated validation."
    ),
}


def validate_view(view: str) -> str:
    if view not in CAMERA_VIEWS:
        raise ValueError(
            f"unknown camera view {view!r}; choose one of "
            + ", ".join(CAMERA_VIEWS)
        )
    return view


def view_warnings(view: str) -> list[str]:
    """Warnings to show/record for a chosen view."""
    validate_view(view)
    warnings = []
    if view.startswith("side"):
        warnings.append(
            "Side view is weak for inversion roll; treat frontal-plane "
            "angles as unvalidated."
        )
    if view.startswith("front"):
        warnings.append(
            "Front view captures the face (privacy) and may be occluded "
            "by the projection screen in the lab."
        )
    if view != DEFAULT_VIEW:
        warnings.append(
            f"View '{view}' is supported by design (pipeline accepts and "
            "records it) but is NOT yet validated; posterior/rear is the "
            "primary view for lab validation. Validate this view "
            "separately before trusting its angles."
        )
    return warnings


def resolve_view(
    view: str | None,
    interactive: bool = False,
    input_fn=input,
    print_fn=print,
) -> str:
    """Return the chosen view.

    If ``view`` is given, validate and return it. If not given and
    ``interactive`` is true, prompt with a numbered menu. Otherwise
    default to rear (posterior).
    """
    if view:
        return validate_view(view)
    if not interactive:
        return DEFAULT_VIEW
    print_fn("Where is the phone camera positioned?")
    for i, name in enumerate(CAMERA_VIEWS, start=1):
        marker = " (primary, lab validation)" if name == DEFAULT_VIEW else ""
        print_fn(f"  {i}. {name}{marker}")
    while True:
        answer = input_fn(
            f"Select camera position [1-{len(CAMERA_VIEWS)}, "
            f"Enter = {DEFAULT_VIEW}]: "
        ).strip()
        if not answer:
            return DEFAULT_VIEW
        if answer in CAMERA_VIEWS:
            return answer
        if answer.isdigit() and 1 <= int(answer) <= len(CAMERA_VIEWS):
            return CAMERA_VIEWS[int(answer) - 1]
        print_fn("Please enter a number from the list or a view name.")
