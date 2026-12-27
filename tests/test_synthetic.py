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
