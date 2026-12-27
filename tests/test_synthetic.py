import random
import unittest

from cai_gait.synthetic import (
    SyntheticConfig,
    recover_inversion_deg,
    synthetic_frame,
    synthetic_recovery_experiment,
)


class TestSynthetic(unittest.TestCase):
    def test_exact_recovery_without_noise(self):
        for inversion in (-6.0, 0.0, 5.0, 12.0):
            frame = synthetic_frame(0, inversion, inversion, shank_tilt_deg=3.0)
            for side in ("left", "right"):
                self.assertAlmostEqual(
                    recover_inversion_deg(frame, side), inversion, places=6)

    def test_closer_camera_recovers_better_under_noise(self):
        results = synthetic_recovery_experiment(
            noise_levels_px=(2.0,), foot_half_widths_px=(8.0, 60.0),
            n_frames=300)
        far, close = results
        self.assertLess(close["mae_deg"], far["mae_deg"] / 3)

    def test_noise_is_seeded_and_reproducible(self):
        cfg = SyntheticConfig()
        a = synthetic_frame(0, 8.0, 8.0, config=cfg, noise_px=2.0,
                            rng=random.Random(3))
        b = synthetic_frame(0, 8.0, 8.0, config=cfg, noise_px=2.0,
                            rng=random.Random(3))
        self.assertEqual(a.landmarks, b.landmarks)


if __name__ == "__main__":
    unittest.main()


class TestSyntheticViews(unittest.TestCase):
    def test_frontal_views_recover_better_than_oblique_and_side(self):
        from cai_gait.synthetic import synthetic_view_experiment
        rows = {r["view"]: r for r in synthetic_view_experiment(n_frames=200)}
        self.assertLess(rows["rear"]["mae_deg"], 3.0)
        self.assertLess(rows["front"]["mae_deg"], 3.0)
        self.assertGreater(rows["rear-oblique-right"]["mae_deg"],
                           rows["rear"]["mae_deg"])
        # Side view: roll nearly invisible -> shoe-width gate rejects all.
        self.assertEqual(rows["side-right"]["coverage_pct"], 0.0)

    def test_unknown_view_rejected(self):
        from cai_gait.synthetic import synthetic_view_frame
        with self.assertRaises(ValueError):
            synthetic_view_frame(0, 0.0, "ceiling")

    def test_side_by_side_series_truth_and_gating(self):
        # The live-graph series behind synthetic_<view>_side_by_side
        # composites: truth spans -4..+12, rear usable, side rejected.
        import importlib.util
        from pathlib import Path
        from cai_gait.synthetic import SyntheticViewConfig
        script = (Path(__file__).resolve().parents[1] / "scripts"
                  / "make_synthetic_views.py")
        spec = importlib.util.spec_from_file_location(
            "make_synthetic_views", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cfg = SyntheticViewConfig()
        rear = module.synthetic_side_by_side_series("rear", cfg, seconds=2.0)
        side = module.synthetic_side_by_side_series(
            "side-right", cfg, seconds=2.0)
        truths = [r["left_truth_deg"] for r in rear]
        self.assertGreaterEqual(min(truths), -4.01)
        self.assertLessEqual(max(truths), 12.01)
        self.assertTrue(any(r["left_usable"] for r in rear))
        self.assertFalse(any(r["left_usable"] or r["right_usable"]
                             for r in side))
