import math
import random
import unittest

from cai_gait.agreement import agreement_report


class TestPendingState(unittest.TestCase):
    """No Vicon data yet must never be an error."""

    def test_no_data_is_pending_not_error(self):
        for phone, ref in [(None, None), ([], []), (None, [1.0, 2.0]),
                           ([1.0], None)]:
            report = agreement_report(phone, ref)
            self.assertEqual(report.status, "pending_validation")
            self.assertIsNone(report.icc)
            self.assertIsNone(report.bias_deg)
            self.assertTrue(report.reason)

    def test_insufficient_pairs_is_pending(self):
        report = agreement_report([5.0, 6.0], [5.1, 6.2])
        self.assertEqual(report.status, "pending_validation")
        self.assertEqual(report.n, 2)
        self.assertIsNone(report.icc)

    def test_missing_values_drop_and_count_against_coverage(self):
        phone = [5.0, None, 7.0, float("nan"), 9.0, 11.0]
        ref = [5.0, 6.0, 7.0, 8.0, 9.0, 11.0]
        report = agreement_report(phone, ref)
        self.assertEqual(report.status, "ok")
        self.assertEqual(report.n, 4)
        self.assertAlmostEqual(report.coverage, 4 / 6)

    def test_total_strides_drives_coverage(self):
        report = agreement_report([5.0, 7.0, 9.0], [5.0, 7.0, 9.0],
                                  total_strides=10)
        self.assertAlmostEqual(report.coverage, 0.3)


class TestKnownAnswers(unittest.TestCase):
    def test_perfect_agreement_icc_is_one(self):
        angles = [-4.0, -1.0, 0.0, 2.5, 5.0, 8.0, 12.0]
        report = agreement_report(angles, list(angles))
        self.assertEqual(report.status, "ok")
        self.assertAlmostEqual(report.icc, 1.0)
        self.assertAlmostEqual(report.icc_ci95_low, 1.0)
        self.assertAlmostEqual(report.icc_ci95_high, 1.0)
        self.assertAlmostEqual(report.bias_deg, 0.0)
        self.assertAlmostEqual(report.mae_deg, 0.0)
        self.assertAlmostEqual(report.rmse_deg, 0.0)
        self.assertAlmostEqual(report.loa_low_deg, 0.0)
        self.assertAlmostEqual(report.loa_high_deg, 0.0)
        self.assertAlmostEqual(report.sem_deg, 0.0)
        self.assertAlmostEqual(report.mdc95_deg, 0.0)
        self.assertAlmostEqual(report.coverage, 1.0)

    def test_constant_bias(self):
        reference = [-4.0, -1.0, 0.0, 2.5, 5.0, 8.0, 12.0]
        phone = [r + 2.0 for r in reference]
        report = agreement_report(phone, reference)
        self.assertAlmostEqual(report.bias_deg, 2.0)
        self.assertAlmostEqual(report.mae_deg, 2.0)
        self.assertAlmostEqual(report.rmse_deg, 2.0)
        # No stride-to-stride scatter: LoA collapse onto the bias.
        self.assertAlmostEqual(report.loa_low_deg, 2.0)
        self.assertAlmostEqual(report.loa_high_deg, 2.0)
        # Absolute-agreement ICC must penalise the offset: below 1,
        # even though the two series track perfectly.
        self.assertLess(report.icc, 1.0)
        self.assertGreater(report.icc, 0.0)
        # SEM/MDC must not claim zero error under a constant bias.
        self.assertGreater(report.sem_deg, 0.0)
        self.assertAlmostEqual(
            report.mdc95_deg, 1.96 * math.sqrt(2.0) * report.sem_deg)

    def test_noise_reduces_icc_and_widens_limits(self):
        rng = random.Random(20261227)
        reference = [rng.gauss(5.0, 4.0) for _ in range(60)]
        phone = [r + rng.gauss(0.0, 1.0) for r in reference]
        report = agreement_report(phone, reference)
        self.assertEqual(report.status, "ok")
        self.assertEqual(report.n, 60)
        # True ICC here is about 16 / (16 + 1) ~ 0.94.
        self.assertGreater(report.icc, 0.80)
        self.assertLess(report.icc, 0.99)
        self.assertLessEqual(report.icc_ci95_low, report.icc)
        self.assertGreaterEqual(report.icc_ci95_high, report.icc)
        self.assertAlmostEqual(report.bias_deg, 0.0, delta=0.6)
        self.assertAlmostEqual(report.mae_deg, 0.8, delta=0.35)
        self.assertLess(report.loa_low_deg, -1.0)
        self.assertGreater(report.loa_high_deg, 1.0)
        self.assertGreater(report.mdc95_deg, 1.0)

    def test_more_noise_lower_icc(self):
        rng = random.Random(7)
        reference = [rng.gauss(5.0, 4.0) for _ in range(80)]
        quiet = agreement_report(
            [r + rng.gauss(0.0, 0.5) for r in reference], reference)
        rng = random.Random(7)
        _ = [rng.gauss(5.0, 4.0) for _ in range(80)]
        loud = agreement_report(
            [r + rng.gauss(0.0, 4.0) for r in reference], reference)
        self.assertGreater(quiet.icc, loud.icc)

    def test_as_dict_roundtrip_fields(self):
        report = agreement_report([1.0, 2.0, 3.0, 4.0],
                                  [1.1, 1.9, 3.2, 3.8])
        data = report.as_dict()
        for key in ("status", "n", "coverage", "icc", "icc_ci95_low",
                    "icc_ci95_high", "bias_deg", "mae_deg", "rmse_deg",
                    "loa_low_deg", "loa_high_deg", "sem_deg",
                    "mdc95_deg", "reason"):
            self.assertIn(key, data)


if __name__ == "__main__":
    unittest.main()
