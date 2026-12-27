"""Pose-estimation adapter interfaces.

Approaches under evaluation, all emitting the shared landmark schema:
  A  one camera, conventional 2D pose   -> RTMPose WholeBody (comparator)
  B  one camera, monocular 3D pose      -> RTMW3D candidate (VERIFY:
     availability, licence, runtime and foot-landmark suitability must be
     checked before committing to it)
  C  two cameras, calibrated multi-view -> triangulation
  Baseline: MediaPipe Pose.

The core package has no heavy CV dependencies.  Real model integrations
live behind these interfaces as optional extras; the stubs below raise
informative errors with installation guidance instead of failing obscurely.
"""
from __future__ import annotations

from typing import Iterable, Protocol, runtime_checkable

from .landmarks import FrameLandmarks


@runtime_checkable
class PoseAdapter(Protocol):
    """Anything that turns a video into per-frame landmarks."""

    name: str
    approach: str  # "A_2d" | "B_monocular_3d" | "C_multiview" | "baseline"

    def estimate(self, video_path: str) -> Iterable[FrameLandmarks]:
        ...


class _StubAdapter:
    name = "stub"
    approach = "baseline"
    guidance = ""

    def estimate(self, video_path: str) -> Iterable[FrameLandmarks]:
        raise NotImplementedError(
            f"{self.name} adapter is not integrated yet. {self.guidance} "
            "Implement estimate() to yield FrameLandmarks with the shared "
            "landmark schema (knee/ankle/heel/big_toe/small_toe per side) "
            "and preserved frame timestamps."
        )


class RTMPoseWholeBodyAdapter(_StubAdapter):
    """Approach A: one-camera 2D comparator.

    WholeBody keypoints include heel/big toe/small toe, unlike standard
    17-keypoint models.  Integration route: MMPose / rtmlib (optional
    extra, not a core dependency).
    """

    name = "rtmpose_wholebody"
    approach = "A_2d"
    guidance = "Install the optional pose extra (e.g. `pip install rtmlib onnxruntime`) and load an RTMPose WholeBody model."


class MediaPipeAdapter(_StubAdapter):
    """Baseline/mobile candidate."""

    name = "mediapipe_pose"
    approach = "baseline"
    guidance = "Install the optional extra (`pip install mediapipe`) and map its foot landmarks to the shared schema."


class RTMW3DAdapter(_StubAdapter):
    """Approach B: one-camera monocular 3D candidate.

    VERIFY BEFORE COMMITTING: model availability, licence, runtime cost
    and whether foot landmarks are estimated reliably enough for shoe
    orientation.  Monocular 3D depth is inferred, not measured.
    """

    name = "rtmw3d"
    approach = "B_monocular_3d"
    guidance = "Verify RTMW3D availability/licence/foot landmarks first; then integrate behind this interface."


class TriangulationAdapter(_StubAdapter):
    """Approach C: two calibrated cameras, triangulated 3D landmarks.

    Requires intrinsic/extrinsic calibration and synchronized capture;
    wider camera separation generally improves depth sensitivity.
    """

    name = "calibrated_triangulation"
    approach = "C_multiview"
    guidance = "Provide calibration parameters and synchronized dual-camera video; triangulate shared landmarks per frame."


ADAPTERS = {
    cls.name: cls
    for cls in (RTMPoseWholeBodyAdapter, MediaPipeAdapter, RTMW3DAdapter,
                TriangulationAdapter)
}
