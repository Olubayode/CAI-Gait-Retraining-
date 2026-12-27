"""Pose-estimation adapters.

Approaches under evaluation, all emitting the shared landmark schema:
  A  one camera, conventional 2D pose   -> RTMPose WholeBody (comparator)
  B  one camera, monocular 3D pose      -> RTMW3D via rtmlib ONNX
     (community export of official weights; see RTMW3DAdapter)
  C  two cameras, calibrated multi-view -> triangulation (stub)
  Baseline: MediaPipe Pose.

Approaches A/B and the MediaPipe baseline are real integrations.  They depend
on optional extras (``pip install -e ".[pose]"`` / ``".[mediapipe]"``) and
are imported lazily, so the core package and its tests run stdlib-only.
Coordinates are emitted in **original image pixels** (crop offsets are
added back), with preserved frame timestamps, so downstream code and
overlays always work in full-frame space.

MediaPipe caveat: MediaPipe Pose has heel and a single foot-index (toe)
landmark per foot, but no separate big-toe/small-toe points.  ``big_toe``
is mapped from foot-index and ``small_toe`` is *derived* as a lateral
offset from it (see :func:`_mediapipe_landmarks`); the derived point is
flagged ``visible=False`` with capped confidence so quality gating treats
MediaPipe transverse foot lines as unusable for angle measurement until
validated.  RTMPose WholeBody estimates all six foot keypoints directly.
"""
from __future__ import annotations

import math
import os
from pathlib import Path
from typing import Iterable, Iterator, Protocol, runtime_checkable

from .landmarks import FrameLandmarks, Landmark

# Crop box in original image pixels: (x0, y0, x1, y1).
CropBox = tuple[int, int, int, int]


@runtime_checkable
class PoseAdapter(Protocol):
    """Anything that turns a video into per-frame landmarks."""

    name: str
    approach: str  # "A_2d" | "B_monocular_3d" | "C_multiview" | "baseline"

    def estimate(self, video_path: str) -> Iterable[FrameLandmarks]:
        ...


def _require(module: str, extra: str, install: str):
    try:
        return __import__(module)
    except ImportError as exc:
        raise ImportError(
            f"{module} is not installed. Install the optional extra: "
            f"`pip install -e \".[{extra}]\"` ({install})."
        ) from exc


def _iter_frames(
    video_path: str,
    crop: CropBox | None = None,
    start_s: float = 0.0,
    end_s: float | None = None,
    frame_stride: int = 1,
) -> Iterator[tuple[int, float, object]]:
    """Yield (frame_index, timestamp_s, BGR frame) using OpenCV.

    Timestamps come from the container position of each decoded frame
    (``CAP_PROP_POS_MSEC``), falling back to frame_index / fps.
    """
    cv2 = _require("cv2", "pose", "pip install opencv-python-headless")
    if not Path(video_path).exists():
        raise FileNotFoundError(f"video not found: {video_path}")
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise ValueError(f"could not open video: {video_path}")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    if start_s > 0:
        cap.set(cv2.CAP_PROP_POS_MSEC, start_s * 1000.0)
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            idx = int(cap.get(cv2.CAP_PROP_POS_FRAMES)) - 1
            ts_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
            ts = ts_ms / 1000.0 if ts_ms > 0 else idx / fps
            if end_s is not None and ts > end_s:
                break
            if frame_stride > 1 and idx % frame_stride != 0:
                continue
            if crop is not None:
                x0, y0, x1, y1 = crop
                frame = frame[y0:y1, x0:x1]
            yield idx, ts, frame
    finally:
        cap.release()


def _offset(crop: CropBox | None) -> tuple[float, float]:
    return (float(crop[0]), float(crop[1])) if crop else (0.0, 0.0)


# COCO-WholeBody indices (RTMW / RTMPose WholeBody, 133 keypoints).
_WHOLEBODY_INDEX = {
    "left_knee": 13, "right_knee": 14,
    "left_ankle": 15, "right_ankle": 16,
    "left_big_toe": 17, "left_small_toe": 18, "left_heel": 19,
    "right_big_toe": 20, "right_small_toe": 21, "right_heel": 22,
}

# rtmlib Wholebody mode -> pose model (detector skipped when a fixed
# person box is supplied; weights auto-download to ~/.cache/rtmlib).
_RTM_POSE_URL = {
    "balanced": "https://download.openmmlab.com/mmpose/v1/projects/rtmw/onnx_sdk/rtmw-dw-x-l_simcc-cocktail14_270e-256x192_20231122.zip",
    "performance": "https://download.openmmlab.com/mmpose/v1/projects/rtmw/onnx_sdk/rtmw-dw-x-l_simcc-cocktail14_270e-384x288_20231122.zip",
    "lightweight": "https://download.openmmlab.com/mmpose/v1/projects/rtmw/onnx_sdk/rtmw-dw-l-m_simcc-cocktail14_270e-256x192_20231122.zip",
}
_RTM_POSE_INPUT = {
    "balanced": (192, 256), "performance": (288, 384), "lightweight": (192, 256),
}


class RTMPoseWholeBodyAdapter:
    """Approach A: one-camera 2D RTMPose/RTMW WholeBody via rtmlib.

    WholeBody keypoints include heel/big toe/small toe, unlike standard
    17-keypoint models.  With ``person_box`` (in cropped-frame pixels)
    the YOLOX detector is skipped and the pose model runs on that fixed
    box — much faster and avoids detecting operators/other people in
    lab footage.  Without it, the full rtmlib Wholebody pipeline
    (detector + pose) runs and the largest detection is used.
    """

    name = "rtmpose_wholebody"
    approach = "A_2d"

    def __init__(
        self,
        mode: str = "balanced",
        person_box: tuple[float, float, float, float] | None = None,
        device: str = "cpu",
    ) -> None:
        if mode not in _RTM_POSE_URL:
            raise ValueError(f"mode must be one of {sorted(_RTM_POSE_URL)}")
        self.mode = mode
        self.person_box = person_box
        self.device = device
        self._model = None

    def _load(self):
        if self._model is None:
            rtmlib = _require("rtmlib", "pose", "pip install rtmlib onnxruntime")
            if self.person_box is not None:
                self._model = rtmlib.RTMPose(
                    onnx_model=_RTM_POSE_URL[self.mode],
                    model_input_size=_RTM_POSE_INPUT[self.mode],
                    backend="onnxruntime", device=self.device,
                )
            else:
                self._model = rtmlib.Wholebody(
                    mode=self.mode, backend="onnxruntime", device=self.device)
        return self._model

    def estimate(
        self,
        video_path: str,
        crop: CropBox | None = None,
        start_s: float = 0.0,
        end_s: float | None = None,
        frame_stride: int = 1,
    ) -> Iterable[FrameLandmarks]:
        if not Path(video_path).exists():
            raise FileNotFoundError(f"video not found: {video_path}")
        model = self._load()
        ox, oy = _offset(crop)
        for idx, ts, frame in _iter_frames(video_path, crop, start_s, end_s,
                                           frame_stride):
            if self.person_box is not None:
                keypoints, scores = model(frame, bboxes=[list(self.person_box)])
            else:
                keypoints, scores = model(frame)
            if keypoints is None or len(keypoints) == 0:
                continue
            # Largest person by keypoint bounding-box area.
            areas = [
                (kp[:, 0].max() - kp[:, 0].min()) * (kp[:, 1].max() - kp[:, 1].min())
                for kp in keypoints
            ]
            person = int(max(range(len(areas)), key=lambda i: areas[i]))
            kp, sc = keypoints[person], scores[person]
            landmarks = tuple(
                Landmark(
                    name=name,
                    x=float(kp[i][0]) + ox,
                    y=float(kp[i][1]) + oy,
                    confidence=float(min(max(sc[i], 0.0), 1.0)),
                    visible=bool(sc[i] >= 0.3),
                )
                for name, i in _WHOLEBODY_INDEX.items()
            )
            yield FrameLandmarks(frame_index=idx, timestamp_s=ts,
                                 landmarks=landmarks, source=self.name)


# MediaPipe Pose (33 landmarks) indices.
_MEDIAPIPE_INDEX = {
    "left_knee": 25, "right_knee": 26,
    "left_ankle": 27, "right_ankle": 28,
    "left_heel": 29, "right_heel": 30,
    "left_big_toe": 31, "right_big_toe": 32,  # foot_index
}

MEDIAPIPE_MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task"
)


def _default_mediapipe_model() -> Path | None:
    env = os.environ.get("CAI_MEDIAPIPE_POSE_MODEL")
    candidates = [Path(env)] if env else []
    candidates += [
        Path.home() / ".cache/cai-gait/models/pose_landmarker_heavy.task",
        Path("models/pose_landmarker_heavy.task"),
    ]
    return next((p for p in candidates if p.exists()), None)


def _mediapipe_landmarks(pose, width: int, height: int,
                         ox: float, oy: float) -> tuple[Landmark, ...]:
    """Map one MediaPipe pose (normalized coords) to the shared schema.

    ``small_toe`` is derived: foot-index shifted laterally (away from the
    other ankle) by 35% of the heel->foot-index distance.  It is flagged
    not-visible with confidence capped at 0.49 so quality gating rejects
    it; it exists only so the schema is complete and overlays can show
    the approximation explicitly.
    """
    pts: dict[str, tuple[float, float, float]] = {}
    for name, i in _MEDIAPIPE_INDEX.items():
        p = pose[i]
        conf = p.presence if p.presence is not None else p.visibility
        pts[name] = (p.x * width + ox, p.y * height + oy,
                     float(conf) if conf is not None else 0.0)
    landmarks: list[Landmark] = []
    for side, other in (("left", "right"), ("right", "left")):
        for part in ("knee", "ankle", "heel", "big_toe"):
            x, y, conf = pts[f"{side}_{part}"]
            landmarks.append(Landmark(
                name=f"{side}_{part}", x=x, y=y,
                confidence=min(max(conf, 0.0), 1.0), visible=conf >= 0.3))
        hx, hy, _ = pts[f"{side}_heel"]
        tx, ty, tconf = pts[f"{side}_big_toe"]
        ax, _, _ = pts[f"{side}_ankle"]
        oax, _, _ = pts[f"{other}_ankle"]
        dx, dy = tx - hx, ty - hy
        length = math.hypot(dx, dy) or 1.0
        # Perpendicular to heel->toe, pointing away from the other foot.
        px, py = -dy / length, dx / length
        if (ax + px - oax) * (ax - oax) < 0:
            px, py = -px, -py
        offset = 0.35 * length
        landmarks.append(Landmark(
            name=f"{side}_small_toe",
            x=tx + px * offset, y=ty + py * offset,
            confidence=min(0.49, max(tconf, 0.0)), visible=False))
    return tuple(landmarks)


class MediaPipeAdapter:
    """Baseline/mobile candidate: MediaPipe Pose Landmarker (Tasks API).

    Requires the ``pose_landmarker_heavy.task`` model bundle (or another
    Pose Landmarker variant); see ``MEDIAPIPE_MODEL_URL``.  Search order:
    ``model_path`` argument, ``$CAI_MEDIAPIPE_POSE_MODEL``,
    ``~/.cache/cai-gait/models/``, ``./models/``.
    """

    name = "mediapipe_pose"
    approach = "baseline"

    def __init__(
        self,
        model_path: str | None = None,
        min_detection_confidence: float = 0.3,
        min_presence_confidence: float = 0.3,
        upscale: float = 1.0,
    ) -> None:
        self.model_path = model_path
        self.min_detection_confidence = min_detection_confidence
        self.min_presence_confidence = min_presence_confidence
        self.upscale = upscale

    def _landmarker(self):
        mp = _require("mediapipe", "mediapipe", "pip install mediapipe")
        cv2 = _require("cv2", "pose", "pip install opencv-python-headless")
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision

        path = Path(self.model_path) if self.model_path else _default_mediapipe_model()
        if path is None or not path.exists():
            raise FileNotFoundError(
                "MediaPipe Pose Landmarker model not found. Download "
                f"{MEDIAPIPE_MODEL_URL} to "
                "~/.cache/cai-gait/models/pose_landmarker_heavy.task "
                "or pass model_path / set $CAI_MEDIAPIPE_POSE_MODEL.")
        options = vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(path)),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=1,
            min_pose_detection_confidence=self.min_detection_confidence,
            min_pose_presence_confidence=self.min_presence_confidence,
        )
        return mp, cv2, vision.PoseLandmarker.create_from_options(options)

    def estimate(
        self,
        video_path: str,
        crop: CropBox | None = None,
        start_s: float = 0.0,
        end_s: float | None = None,
        frame_stride: int = 1,
    ) -> Iterable[FrameLandmarks]:
        mp, cv2, landmarker = self._landmarker()
        ox, oy = _offset(crop)
        last_ms = -1
        with landmarker:
            for idx, ts, frame in _iter_frames(video_path, crop, start_s,
                                               end_s, frame_stride):
                height, width = frame.shape[:2]
                if self.upscale != 1.0:
                    frame = cv2.resize(
                        frame, None, fx=self.upscale, fy=self.upscale,
                        interpolation=cv2.INTER_CUBIC)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                # detect_for_video needs strictly increasing timestamps.
                ts_ms = max(int(ts * 1000), last_ms + 1)
                last_ms = ts_ms
                result = landmarker.detect_for_video(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts_ms)
                if not result.pose_landmarks:
                    continue
                landmarks = _mediapipe_landmarks(
                    result.pose_landmarks[0], width, height, ox, oy)
                yield FrameLandmarks(frame_index=idx, timestamp_s=ts,
                                     landmarks=landmarks, source=self.name)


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


RTMW3D_ONNX_URL = (
    "https://huggingface.co/Soykaf/RTMW3D-x/resolve/main/onnx/"
    "rtmw3d-x_8xb64_cocktail14-384x288-b0a0eab7_20240626.onnx"
)
# rtmlib RTMPose3d decode: z_m = (z_model_px / (384/2) - 1) * z_range.
RTMW3D_Z_RANGE_M = 2.1744869
RTMW3D_INPUT = (288, 384)  # (w, h)


class RTMW3DAdapter:
    """Approach B: one-camera monocular 3D (RTMW3D) via rtmlib ONNX.

    Wired 2026-12-27 without the mmpose/mmcv stack: rtmlib's
    ``RTMPose3d`` runs a community ONNX export of the official
    OpenMMLab RTMW3D-x Cocktail14 weights (Apache-2.0 model;
    133 keypoints incl. heel/big toe/small toe 17-22; ~369 MB,
    auto-downloaded to ~/.cache/rtmlib).  The export is community,
    not official OpenMMLab, so provenance is recorded in every run
    manifest and outputs stay research-only.

    Landmarks: x/y are the model's 2D keypoints in original image
    pixels (comparable with Approach A); ``z`` is root-relative
    depth in metres.  ``metres_per_px`` places x/y in the same
    metric frame as z under the documented assumption that model
    x/y pixels share the z decode scale (z_range per half input
    height).  Monocular depth is inferred, not measured, and
    foot-landmark accuracy for shoe orientation is unvalidated
    against the laboratory reference.

    With ``person_box`` (cropped-frame pixels) the detector is
    skipped, mirroring RTMPoseWholeBodyAdapter; without it the
    whole frame is the person box.
    """

    name = "rtmw3d"
    approach = "B_monocular_3d"
    model_url = RTMW3D_ONNX_URL

    def __init__(
        self,
        person_box: tuple[float, float, float, float] | None = None,
        device: str = "cpu",
        model_url: str = RTMW3D_ONNX_URL,
    ) -> None:
        self.person_box = person_box
        self.device = device
        self.model_url = model_url
        self._model = None

    def _load(self):
        if self._model is None:
            rtmlib = _require("rtmlib", "pose", "pip install rtmlib onnxruntime")
            self._model = rtmlib.RTMPose3d(
                onnx_model=self.model_url,
                model_input_size=RTMW3D_INPUT,
                backend="onnxruntime", device=self.device,
            )
        return self._model

    def _metres_per_px(self, frame_shape) -> float:
        """Metric scale for image pixels under the z-decode assumption."""
        if self.person_box is not None:
            x0, y0, x1, y1 = self.person_box
            w, h = abs(x1 - x0), abs(y1 - y0)
        else:
            h, w = frame_shape[:2]
        # rtmlib bbox_xyxy2cs(padding=1.25) + top-down affine aspect fit.
        scale_w, scale_h = w * 1.25, h * 1.25
        aspect = RTMW3D_INPUT[0] / RTMW3D_INPUT[1]
        if scale_w / scale_h > aspect:
            scale_h = scale_w / aspect
        else:
            scale_w = scale_h * aspect
        # z: RTMW3D_Z_RANGE_M per (input_h/2) model px; model px per
        # image px vertically = input_h / scale_h.
        return RTMW3D_Z_RANGE_M * scale_h / (RTMW3D_INPUT[1] / 2 * RTMW3D_INPUT[1])

    def estimate(
        self,
        video_path: str,
        crop: CropBox | None = None,
        start_s: float = 0.0,
        end_s: float | None = None,
        frame_stride: int = 1,
    ) -> Iterable[FrameLandmarks]:
        if not Path(video_path).exists():
            raise FileNotFoundError(f"video not found: {video_path}")
        model = self._load()
        ox, oy = _offset(crop)
        for idx, ts, frame in _iter_frames(video_path, crop, start_s, end_s,
                                           frame_stride):
            if self.person_box is not None:
                bboxes = [list(self.person_box)]
            else:
                bboxes = [[0, 0, frame.shape[1], frame.shape[0]]]
            keypoints3d, scores, _simcc, keypoints2d = model(
                frame, bboxes=bboxes)
            if keypoints3d is None or len(keypoints3d) == 0:
                continue
            areas = [
                (kp[:, 0].max() - kp[:, 0].min())
                * (kp[:, 1].max() - kp[:, 1].min())
                for kp in keypoints2d
            ]
            person = int(max(range(len(areas)), key=lambda i: areas[i]))
            kp3, kp2, sc = (keypoints3d[person], keypoints2d[person],
                            scores[person])
            landmarks = tuple(
                Landmark(
                    name=name,
                    x=float(kp2[i][0]) + ox,
                    y=float(kp2[i][1]) + oy,
                    z=float(kp3[i][2]),
                    confidence=float(min(max(sc[i], 0.0), 1.0)),
                    visible=bool(sc[i] >= 0.3),
                )
                for name, i in _WHOLEBODY_INDEX.items()
            )
            yield FrameLandmarks(
                frame_index=idx, timestamp_s=ts, landmarks=landmarks,
                source=self.name,
                metres_per_px=self._metres_per_px(frame.shape))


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
