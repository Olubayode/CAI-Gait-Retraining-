"""Frontal-plane shoe/shank geometry.

Internal convention: inversion is positive, eversion negative.  The
:class:`~cai_gait.convention.Convention` converts to the reporting
convention (sign flip / calibration offset) at output time, so raw values
can be re-derived after convention alignment without re-running tracking.

2D projected angle
------------------
Input points are in a frontal-plane coordinate system with ``y`` pointing
up (convert image coordinates with ``y_up = image_height - y_px`` first).
The foot transverse line runs lateral -> medial (small toe -> big toe);
inversion raises the medial border, so a medial side higher than the
lateral side gives a positive angle.  Because medial/lateral are labelled
anatomically, left and right feet mirror correctly in a posterior view.
The shank tilt from vertical (toward the medial direction) is subtracted
so the result is shoe relative to shank, not shoe relative to the floor.

This is a *projected proxy*: heel/toe points do not define a complete
anatomical foot coordinate system, and two shank points do not define full
3D shank orientation.  Validation against the laboratory reference decides
whether the proxy reproduces the target construct.

3D relative rotation
--------------------
Segment frames are built by orthonormalizing two measured axes; the
relative rotation ``R_shank^T @ R_shoe`` is decomposed with a configurable
Euler sequence.  Axis definitions must match the laboratory model for the
decomposed components to be comparable; mismatched axes leak rotation
between dorsiflexion, inversion and internal rotation.
"""
from __future__ import annotations

import math
from typing import Sequence

from .convention import Convention

Vec2 = tuple[float, float]
Vec3 = tuple[float, float, float]
Mat3 = tuple[Vec3, Vec3, Vec3]


def frontal_plane_angle_deg(
    shank_proximal: Vec2,
    shank_distal: Vec2,
    foot_lateral: Vec2,
    foot_medial: Vec2,
    convention: Convention | None = None,
) -> float:
    """Projected frontal-plane shoe-relative-to-shank angle in degrees.

    Positive = inversion under the default convention.  Points use
    ``y``-up frontal-plane coordinates (see module docstring).
    """
    dx = foot_medial[0] - foot_lateral[0]
    dy = foot_medial[1] - foot_lateral[1]
    if abs(dx) < 1e-9:
        raise ValueError("foot transverse line has no horizontal extent")
    medial_direction = 1.0 if dx > 0 else -1.0
    foot_tilt = math.degrees(math.atan2(dy, abs(dx)))

    shank_dx = (shank_proximal[0] - shank_distal[0]) * medial_direction
    shank_dy = shank_proximal[1] - shank_distal[1]
    if abs(shank_dy) < 1e-9:
        raise ValueError("shank line has no vertical extent")
    shank_tilt = math.degrees(math.atan2(shank_dx, shank_dy))

    internal = foot_tilt - shank_tilt
    return (convention or Convention()).convert_angle_deg(internal)


def frontal_roll_3d_deg(
    knee: Vec3, ankle: Vec3, heel: Vec3,
    foot_lateral: Vec3, foot_medial: Vec3,
    convention: Convention | None = None,
) -> float:
    """Exploratory 3D frontal-plane shoe roll relative to shank (degrees).

    Points are metric with ``y`` up.  Roll is the elevation of the
    lateral->medial transverse foot line around the foot long axis
    (heel -> mid-toe): medial border raised = inversion positive.
    The shank frontal tilt (knee vs ankle, projected to the frontal
    plane) is subtracted, mirroring :func:`frontal_plane_angle_deg`.

    This is NOT the MotionMonitor segment definition: heel/toe points
    do not define the lab shoe coordinate system, monocular depth is
    inferred, and axis alignment is unvalidated.  Research proxy only.
    """
    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def dot(a, b):
        return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]

    def norm(a):
        n = math.sqrt(dot(a, a))
        if n < 1e-12:
            raise ValueError("degenerate 3D foot/shank points")
        return (a[0] / n, a[1] / n, a[2] / n)

    mid_toe = tuple((foot_lateral[i] + foot_medial[i]) / 2 for i in range(3))
    long_axis = norm(sub(mid_toe, heel))
    transverse = sub(foot_medial, foot_lateral)
    # Component of transverse line perpendicular to the long axis.
    d = dot(transverse, long_axis)
    v_perp = norm(tuple(transverse[i] - d * long_axis[i] for i in range(3)))
    up = (0.0, 1.0, 0.0)
    d_up = dot(up, long_axis)
    up_perp = norm(tuple(up[i] - d_up * long_axis[i] for i in range(3)))
    roll = math.degrees(math.asin(max(-1.0, min(1.0, dot(v_perp, up_perp)))))
    # Sign: asin gives medial elevation only if transverse points medially
    # in the frontal sense; v_perp.y already encodes raised medial border
    # for both feet because medial/lateral are anatomical labels.
    dx = foot_medial[0] - foot_lateral[0]
    medial_direction = 1.0 if dx > 0 else -1.0
    shank_dx = (knee[0] - ankle[0]) * medial_direction
    shank_dy = knee[1] - ankle[1]
    if abs(shank_dy) < 1e-12:
        raise ValueError("shank line has no vertical extent")
    shank_tilt = math.degrees(math.atan2(shank_dx, shank_dy))
    internal = roll - shank_tilt
    return (convention or Convention()).convert_angle_deg(internal)


# --- small 3D linear-algebra helpers (stdlib only) -------------------------

def _dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a: Vec3, b: Vec3) -> Vec3:
    return (a[1] * b[2] - a[2] * b[1],
            a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0])


def _norm(a: Vec3) -> Vec3:
    n = math.sqrt(_dot(a, a))
    if n < 1e-12:
        raise ValueError("cannot normalize a zero vector")
    return (a[0] / n, a[1] / n, a[2] / n)


def _sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def segment_frame(primary_axis: Vec3, secondary_axis: Vec3) -> Mat3:
    """Right-handed orthonormal frame (columns X, Y, Z as rows here).

    ``primary_axis`` becomes X; ``secondary_axis`` is orthogonalized into
    the XY plane as Y; Z = X x Y.  Returned as a tuple of column vectors.
    """
    x = _norm(primary_axis)
    z = _norm(_cross(x, secondary_axis))
    y = _cross(z, x)
    return (x, y, z)


def _mat_from_columns(cols: Mat3) -> Mat3:
    return tuple(tuple(cols[c][r] for c in range(3)) for r in range(3))  # type: ignore[return-value]


def _transpose(m: Mat3) -> Mat3:
    return tuple(tuple(m[c][r] for c in range(3)) for r in range(3))  # type: ignore[return-value]


def _matmul(a: Mat3, b: Mat3) -> Mat3:
    return tuple(
        tuple(sum(a[r][k] * b[k][c] for k in range(3)) for c in range(3))
        for r in range(3)
    )  # type: ignore[return-value]


def axis_rotation(axis: str, angle_deg: float) -> Mat3:
    t = math.radians(angle_deg)
    c, s = math.cos(t), math.sin(t)
    if axis == "X":
        return ((1, 0, 0), (0, c, -s), (0, s, c))
    if axis == "Y":
        return ((c, 0, s), (0, 1, 0), (-s, 0, c))
    if axis == "Z":
        return ((c, -s, 0), (s, c, 0), (0, 0, 1))
    raise ValueError(f"unknown axis {axis}")


def compose_euler_deg(sequence: str, angles_deg: Sequence[float]) -> Mat3:
    """R = R_a(a) @ R_b(b) @ R_c(c) for sequence 'abc' (e.g. 'XYZ')."""
    if len(sequence) != 3 or len(angles_deg) != 3:
        raise ValueError("sequence and angles must both have length 3")
    result: Mat3 = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
    for axis, angle in zip(sequence, angles_deg):
        result = _matmul(result, axis_rotation(axis, angle))
    return result


def decompose_euler_deg(rotation: Mat3, sequence: str) -> tuple[float, float, float]:
    """Inverse of :func:`compose_euler_deg` for Tait-Bryan sequences."""
    idx = {"X": 0, "Y": 1, "Z": 2}
    if sorted(sequence) != ["X", "Y", "Z"]:
        raise ValueError("sequence must be a permutation of XYZ")
    i, j, k = (idx[a] for a in sequence)
    # Parity of the permutation: +1 for cyclic (XYZ, YZX, ZXY), -1 otherwise.
    parity = 1 if sequence in ("XYZ", "YZX", "ZXY") else -1
    r = rotation
    middle = math.asin(max(-1.0, min(1.0, parity * r[i][k])))
    if abs(math.cos(middle)) < 1e-9:
        # Gimbal lock: fold the third rotation into the first.
        first = math.atan2(-parity * r[j][i], r[j][j])
        third = 0.0
    else:
        first = math.atan2(-parity * r[j][k], r[k][k])
        third = math.atan2(-parity * r[i][j], r[i][i])
    return (math.degrees(first), math.degrees(middle), math.degrees(third))


def relative_rotation(shank_frame_cols: Mat3, shoe_frame_cols: Mat3) -> Mat3:
    """Shoe orientation relative to shank: R_shank^T @ R_shoe."""
    return _matmul(_transpose(_mat_from_columns(shank_frame_cols)),
                   _mat_from_columns(shoe_frame_cols))


def relative_euler_deg(
    shank_frame_cols: Mat3,
    shoe_frame_cols: Mat3,
    convention: Convention | None = None,
) -> dict[str, float]:
    """Decompose shoe-relative-to-shank rotation by axis label.

    The frontal-plane component is reported under ``"frontal"`` after the
    convention sign/offset conversion; all components are also returned
    under their axis letters, unconverted, for re-derivation.
    """
    conv = convention or Convention()
    angles = decompose_euler_deg(
        relative_rotation(shank_frame_cols, shoe_frame_cols), conv.rotation_sequence
    )
    by_axis = dict(zip(conv.rotation_sequence, angles))
    by_axis["frontal"] = conv.convert_angle_deg(by_axis[conv.frontal_axis])
    return by_axis
