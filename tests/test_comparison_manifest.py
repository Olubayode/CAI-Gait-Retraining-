import json
import tempfile
import unittest
from pathlib import Path

from cai_gait.adapters import ADAPTERS
from cai_gait.cli import run_demo
from cai_gait.comparison import compare_baseline_cue
from cai_gait.convention import Convention, load_convention
from cai_gait.ingest import VideoMetadata
from cai_gait.manifest import build_manifest, convention_hash, write_manifest


class TestComparison(unittest.TestCase):
    def test_reduced_inversion_beyond_mdc(self):
        baseline = [9.0, 9.4, 8.6, 9.2, 8.8, 9.1, 8.9, 9.3, 8.7, 9.0]
        cue = [4.0, 4.3, 3.7, 4.1, 3.9, 4.2, 3.8, 4.0, 4.1, 3.9]
        result = compare_baseline_cue(baseline, cue)
        self.assertEqual(result.verdict, "reduced_inversion")
        self.assertLess(result.difference_deg, -result.mdc95_deg)

    def test_within_noise(self):
        baseline = [9.0, 10.0, 8.0, 9.5, 8.5, 9.2, 8.8, 9.1, 8.9, 9.0]
        cue = [8.8, 9.8, 7.9, 9.3, 8.4, 9.0, 8.6, 8.9, 8.7, 8.8]
        self.assertEqual(compare_baseline_cue(baseline, cue).verdict, "within_noise")

    def test_indeterminate_too_few_strides(self):
        result = compare_baseline_cue([9.0, 9.1], [4.0, 4.1])
        self.assertEqual(result.verdict, "indeterminate")

    def test_supplied_mdc(self):
        baseline = [9.0] * 10
        cue = [7.0] * 10
        self.assertEqual(
            compare_baseline_cue(baseline, cue, mdc95_deg=3.0).verdict,
            "within_noise")


class TestManifestAndConfig(unittest.TestCase):
    def test_manifest_roundtrip(self):
        manifest = build_manifest(Convention(), "synthetic_demo", {"seed": 1})
        with tempfile.TemporaryDirectory() as tmp:
            path = write_manifest(Path(tmp) / "manifest.json", manifest)
            loaded = json.loads(path.read_text())
        self.assertTrue(loaded["research_only"])
        self.assertEqual(loaded["convention_hash"], convention_hash(Convention()))
        self.assertEqual(loaded["convention"]["force_threshold_n"], 20.0)

    def test_default_convention_file(self):
        path = Path(__file__).resolve().parents[1] / "configs" / "default_convention.json"
        conv = load_convention(path)
        self.assertTrue(conv.inversion_positive)
        self.assertEqual(conv.segment_definition, "whole_shoe_relative_to_shank")

    def test_invalid_convention_rejected(self):
        with self.assertRaises(ValueError):
            Convention(rotation_sequence="ABC")


class TestAdaptersAndIngest(unittest.TestCase):
    def test_stubs_raise_informative(self):
        # Triangulation is still a stub; RTMW3D is wired (see below).
        for name in ("calibrated_triangulation",):
            with self.assertRaises(NotImplementedError):
                list(ADAPTERS[name]().estimate("video.mp4"))

    def test_real_adapters_fail_informatively_without_deps_or_video(self):
        # With optional deps installed this raises FileNotFoundError for
        # the missing video/model; without them, ImportError guidance.
        for name in ("rtmpose_wholebody", "mediapipe_pose", "rtmw3d"):
            with self.assertRaises((ImportError, FileNotFoundError, ValueError)):
                list(ADAPTERS[name]().estimate("does_not_exist.mp4"))

    def test_mediapipe_small_toe_is_derived_and_flagged(self):
        from cai_gait.adapters import _mediapipe_landmarks

        class P:
            def __init__(self, x, y):
                self.x, self.y = x, y
                self.visibility = 0.9
                self.presence = 0.9

        pose = [P(0.5, 0.5)] * 33
        pose[25], pose[26] = P(0.45, 0.6), P(0.55, 0.6)   # knees
        pose[27], pose[28] = P(0.44, 0.85), P(0.56, 0.85)  # ankles
        pose[29], pose[30] = P(0.44, 0.92), P(0.56, 0.92)  # heels
        pose[31], pose[32] = P(0.45, 0.95), P(0.55, 0.95)  # foot index
        landmarks = {lm.name: lm for lm in _mediapipe_landmarks(pose, 1000, 1000, 0, 0)}
        self.assertEqual(len(landmarks), 10)
        for side in ("left", "right"):
            small = landmarks[f"{side}_small_toe"]
            self.assertFalse(small.visible)
            self.assertLessEqual(small.confidence, 0.49)

    def test_dropped_frames(self):
        meta = VideoMetadata(
            path="v.mp4", width_px=1920, height_px=1080, nominal_fps=60,
            frame_timestamps_s=tuple([i / 60 for i in range(10)] + [0.25, 0.27]))
        self.assertTrue(meta.dropped_frame_indices())

    def test_demo_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = run_demo(Path(tmp), Convention(), seed=7)
            self.assertTrue((Path(tmp) / "report.json").exists())
            self.assertTrue((Path(tmp) / "strides.csv").exists())
            self.assertTrue((Path(tmp) / "manifest.json").exists())
        self.assertTrue(report["synthetic"])
        self.assertEqual(report["comparison"]["verdict"], "reduced_inversion")


if __name__ == "__main__":
    unittest.main()
