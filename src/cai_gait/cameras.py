"""Camera setup: how many cameras, where each sits, which leg it focuses.

Design rule (kept deliberately simple for the clinician):

* **One camera** — the user selects only the camera *position*
  (rear/front/oblique/side). That single camera tracks **both legs**.
  The user is never asked which camera is for the right leg and which
  is for the left leg, because there is only one camera.
* **Multiple cameras** — the user assigns a focus leg to each camera:
  which camera focuses on the **right** leg and which camera focuses
  on the **left** leg, and each camera's position is selectable
  independently (e.g. right-leg camera rear-oblique-right, left-leg
  camera rear-oblique-left, so each foot is seen without the other
  leg occluding it).

The resolved setup is recorded verbatim in the run manifest/stats so a
result can always be traced back to the exact camera arrangement.
"""
from __future__ import annotations

from dataclasses import dataclass

from .views import CAMERA_VIEWS, DEFAULT_VIEW, resolve_view, validate_view

FOCUS_LEGS = ("both", "left", "right")

#: Sensible two-camera defaults: each camera on its leg's side, rear
#: oblique, so neither foot hides behind the other leg.
DEFAULT_MULTI_VIEWS = {
    "left": "rear-oblique-left",
    "right": "rear-oblique-right",
}


@dataclass(frozen=True)
class CameraAssignment:
    """One camera: its id, position, and the leg it focuses on."""

    camera_id: str
    view: str
    focus_leg: str = "both"  # "both" (single camera) | "left" | "right"

    def __post_init__(self):
        validate_view(self.view)
        if self.focus_leg not in FOCUS_LEGS:
            raise ValueError(
                f"focus_leg must be one of {FOCUS_LEGS}, "
                f"got {self.focus_leg!r}")
        if not self.camera_id:
            raise ValueError("camera_id must not be empty")

    def to_dict(self) -> dict:
        return {"camera_id": self.camera_id, "view": self.view,
                "focus_leg": self.focus_leg}


@dataclass(frozen=True)
class CameraSetup:
    """A validated set of camera assignments for one recording session."""

    cameras: tuple[CameraAssignment, ...]

    def __post_init__(self):
        if not self.cameras:
            raise ValueError("camera setup needs at least one camera")
        ids = [c.camera_id for c in self.cameras]
        if len(set(ids)) != len(ids):
            raise ValueError(f"duplicate camera ids: {ids}")
        if len(self.cameras) == 1:
            if self.cameras[0].focus_leg != "both":
                raise ValueError(
                    "a single camera tracks both legs; focus_leg must "
                    "be 'both' (do not ask right/left for one camera)")
        else:
            focused = {c.focus_leg for c in self.cameras}
            if "both" in focused:
                raise ValueError(
                    "with multiple cameras each camera focuses on one "
                    "leg ('left' or 'right'), not 'both'")
            missing = {"left", "right"} - focused
            if missing:
                raise ValueError(
                    "multiple cameras must cover both legs; no camera "
                    f"assigned to: {', '.join(sorted(missing))}")

    @property
    def is_single(self) -> bool:
        return len(self.cameras) == 1

    def camera_for_leg(self, leg: str) -> CameraAssignment:
        """The camera responsible for ``leg`` ('left' or 'right')."""
        if leg not in ("left", "right"):
            raise ValueError(f"leg must be 'left' or 'right', got {leg!r}")
        for cam in self.cameras:
            if cam.focus_leg in ("both", leg):
                return cam
        raise ValueError(f"no camera assigned to the {leg} leg")

    def get(self, camera_id: str) -> CameraAssignment:
        for cam in self.cameras:
            if cam.camera_id == camera_id:
                return cam
        raise ValueError(
            f"unknown camera {camera_id!r}; setup has "
            + ", ".join(c.camera_id for c in self.cameras))

    def to_dict(self) -> dict:
        return {
            "camera_count": len(self.cameras),
            "mode": "single" if self.is_single else "multi",
            "cameras": [c.to_dict() for c in self.cameras],
            "leg_assignment": {
                leg: self.camera_for_leg(leg).camera_id
                for leg in ("left", "right")
            },
        }


def single_camera(view: str = DEFAULT_VIEW,
                  camera_id: str = "camera-1") -> CameraSetup:
    """One camera at ``view``, tracking both legs. No leg question."""
    return CameraSetup((CameraAssignment(camera_id, view, "both"),))


def multi_camera(right_view: str | None = None,
                 left_view: str | None = None,
                 extra: tuple[CameraAssignment, ...] = ()) -> CameraSetup:
    """Two (or more) cameras with an explicit leg assignment.

    ``right_view`` is the position of the camera focusing on the right
    leg, ``left_view`` the position of the camera focusing on the left
    leg. Defaults are rear-oblique on each leg's own side.
    """
    cameras = (
        CameraAssignment("camera-left",
                         left_view or DEFAULT_MULTI_VIEWS["left"], "left"),
        CameraAssignment("camera-right",
                         right_view or DEFAULT_MULTI_VIEWS["right"], "right"),
    ) + tuple(extra)
    return CameraSetup(cameras)


def parse_camera_spec(spec: str) -> CameraAssignment:
    """Parse ``camera_id=view:focus_leg`` (focus defaults to 'both')."""
    try:
        camera_id, rest = spec.split("=", 1)
        parts = rest.split(":")
        view = parts[0]
        focus = parts[1] if len(parts) > 1 else "both"
    except ValueError:
        raise ValueError(
            f"camera spec must look like 'camera-1=rear' or "
            f"'camera-right=rear-oblique-right:right', got {spec!r}")
    return CameraAssignment(camera_id.strip(), view.strip(), focus.strip())


def _prompt_leg_view(leg: str, input_fn, print_fn) -> str:
    print_fn(f"Which position is the camera focusing on the {leg} leg?")
    for i, name in enumerate(CAMERA_VIEWS, start=1):
        marker = (" (default)" if name == DEFAULT_MULTI_VIEWS[leg] else "")
        print_fn(f"  {i}. {name}{marker}")
    while True:
        answer = input_fn(
            f"Select {leg}-leg camera position "
            f"[Enter = {DEFAULT_MULTI_VIEWS[leg]}]: ").strip()
        if not answer:
            return DEFAULT_MULTI_VIEWS[leg]
        if answer in CAMERA_VIEWS:
            return answer
        if answer.isdigit() and 1 <= int(answer) <= len(CAMERA_VIEWS):
            return CAMERA_VIEWS[int(answer) - 1]
        print_fn("Please enter a number from the list or a view name.")


def resolve_camera_setup(
    camera_count: int = 1,
    view: str | None = None,
    right_camera_view: str | None = None,
    left_camera_view: str | None = None,
    specs: list[str] | None = None,
    interactive: bool = False,
    input_fn=input,
    print_fn=print,
) -> CameraSetup:
    """Resolve CLI choices into a validated :class:`CameraSetup`.

    * ``specs`` (explicit ``id=view:focus`` entries) win when given.
    * ``camera_count == 1``: only the position is selected (prompted
      when interactive and not given); the camera tracks both legs and
      **no right/left question is ever asked**.
    * ``camera_count >= 2``: a right-leg and a left-leg camera are
      assigned, each position selectable; when interactive and a
      position is not given, the user is prompted per leg.
    """
    if specs:
        return CameraSetup(tuple(parse_camera_spec(s) for s in specs))
    if camera_count < 1:
        raise ValueError("camera_count must be at least 1")
    if camera_count == 1:
        chosen = resolve_view(view, interactive=interactive,
                              input_fn=input_fn, print_fn=print_fn)
        return single_camera(chosen)
    if interactive:
        if left_camera_view is None:
            left_camera_view = _prompt_leg_view("left", input_fn, print_fn)
        if right_camera_view is None:
            right_camera_view = _prompt_leg_view("right", input_fn, print_fn)
    return multi_camera(right_view=right_camera_view,
                        left_view=left_camera_view)
