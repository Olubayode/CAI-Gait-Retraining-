"""Tests for scripts/make_report.py helpers (no matplotlib needed)."""
import importlib.util
import unittest
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    "make_report",
    Path(__file__).resolve().parents[1] / "scripts" / "make_report.py")
make_report = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(make_report)


class TestInitialContacts(unittest.TestCase):
    def test_heel_maxima_with_min_stride(self):
        # Heel y (down +) peaks at t=0.5, 1.5, 2.5 s -> three contacts.
        times = [i / 10 for i in range(31)]
        heel_y = [100 - 40 * abs((t % 1.0) - 0.5) * 2 for t in times]
        events = make_report.initial_contacts(times, heel_y)
        self.assertEqual([round(times[i], 1) for i in events],
                         [0.5, 1.5, 2.5])

    def test_min_stride_suppresses_double_peak(self):
        times = [i / 10 for i in range(21)]
        heel_y = [0.0] * 21
        heel_y[5] = heel_y[7] = 10.0  # two peaks 0.2 s apart
        heel_y[15] = 10.0
        events = make_report.initial_contacts(times, heel_y)
        self.assertEqual(len(events), 2)


if __name__ == "__main__":
    unittest.main()
