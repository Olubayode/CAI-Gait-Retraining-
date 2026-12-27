"""Video ingest metadata and timestamp preservation.

Real per-frame timestamps must be preserved end-to-end: assuming a nominal
frame rate hides dropped frames and corrupts event timing.  This module
defines the metadata contract and timing checks without depending on a
video library; probing itself is an optional integration (e.g. ffprobe).
"""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VideoMetadata:
    path: str
    width_px: int
    height_px: int
    nominal_fps: float
    frame_timestamps_s: tuple[float, ...]
    rotation_deg: int = 0
    capture_device: str = "unknown"
    view: str = "posterior"  # posterior | rear_oblique | other (document it)

    def __post_init__(self) -> None:
        ts = self.frame_timestamps_s
        if any(b <= a for a, b in zip(ts, ts[1:])):
            raise ValueError("frame timestamps must be strictly increasing")

    @property
    def duration_s(self) -> float:
        return self.frame_timestamps_s[-1] - self.frame_timestamps_s[0] if len(self.frame_timestamps_s) > 1 else 0.0

    def dropped_frame_indices(self, gap_factor: float = 1.5) -> list[int]:
        """Indices after which the inter-frame gap suggests dropped frames."""
        ts = self.frame_timestamps_s
        if len(ts) < 3:
            return []
        gaps = [b - a for a, b in zip(ts, ts[1:])]
        median_gap = statistics.median(gaps)
        return [i for i, g in enumerate(gaps) if g > gap_factor * median_gap]


def load_metadata_sidecar(path: str | Path) -> VideoMetadata:
    """Load VideoMetadata from a JSON sidecar recorded at capture time."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    data["frame_timestamps_s"] = tuple(data["frame_timestamps_s"])
    return VideoMetadata(**data)


def probe_video(path: str) -> VideoMetadata:
    """Probe a video file. Optional integration, intentionally not core."""
    raise NotImplementedError(
        "Video probing is an optional integration (e.g. ffprobe via "
        "subprocess, or PyAV). It must return real per-frame timestamps, "
        "resolution, rotation and nominal fps as VideoMetadata; do not "
        "synthesize timestamps from nominal fps."
    )
