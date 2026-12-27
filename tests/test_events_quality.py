import unittest

from cai_gait.events import force_events, kinematic_initial_contacts
from cai_gait.landmarks import FrameLandmarks, Landmark, landmark_names
from cai_gait.quality import assess_frame, coverage


class TestForceEvents(unittest.TestCase):
    def test_threshold_crossings(self):
        ts = [i / 100 for i in range(300)]
        force = [600.0 if (0.5 <= t < 1.1 or 1.6 <= t < 2.2) else 0.0 for t in ts]
        events = force_events(ts, force, threshold_n=20.0)
        kinds = [e.kind for e in events]
        self.assertEqual(kinds, ["initial_contact", "toe_off",
                                 "initial_contact", "toe_off"])
        # Interpolated 20 N crossing between 0.49 s (0 N) and 0.50 s (600 N).
        self.assertAlmostEqual(events[0].timestamp_s, 0.4903, places=3)

    def test_threshold_configurable(self):
        ts = [0.0, 0.1, 0.2, 0.3]
        force = [0.0, 15.0, 25.0, 0.0]
        self.assertEqual(len(force_events(ts, force, 20.0, refractory_s=0)), 2)
        self.assertEqual(len(force_events(ts, force, 30.0, refractory_s=0)), 0)

    def test_kinematic_proxy(self):
        ts = [i / 10 for i in range(30)]
        heel = [abs((i % 10) - 5) for i in range(30)]  # minima at 5, 15, 25
        events = kinematic_initial_contacts(ts, heel)
        self.assertEqual([round(e.timestamp_s, 1) for e in events], [0.5, 1.5, 2.5])


def make_frame(confidence=0.9, visible=True):
    return FrameLandmarks(
        frame_index=0, timestamp_s=0.0,
        landmarks=tuple(Landmark(name, 0.0, 0.0, confidence=confidence,
                                 visible=visible)
                        for name in landmark_names()),
        source="test")


class TestQuality(unittest.TestCase):
    def test_good_frame_usable(self):
        self.assertTrue(assess_frame(make_frame(), "right").usable)

    def test_low_confidence_gated(self):
        result = assess_frame(make_frame(confidence=0.2), "right")
        self.assertFalse(result.usable)
        self.assertTrue(any("low_confidence" in r for r in result.reasons))

    def test_invisible_gated(self):
        self.assertFalse(assess_frame(make_frame(visible=False), "left").usable)

    def test_frame_gap_gated(self):
        frame = make_frame()
        result = assess_frame(frame, "right", max_frame_gap_s=0.05,
                              previous_timestamp_s=-0.2)
        self.assertIn("frame_gap", result.reasons)

    def test_coverage(self):
        good = assess_frame(make_frame(), "right")
        bad = assess_frame(make_frame(confidence=0.1), "right")
        self.assertAlmostEqual(coverage([good, good, bad, bad]), 0.5)


if __name__ == "__main__":
    unittest.main()
