import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cai_gait.composite import interpolate_points
from cai_gait.convention import Convention
from cai_gait.manifest import build_manifest
from cai_gait.views import (
    CAMERA_VIEWS, resolve_view, validate_view, view_warnings,
)


class TestViews(unittest.TestCase):
    def test_all_views_valid(self):
        for v in CAMERA_VIEWS:
            self.assertEqual(validate_view(v), v)

    def test_invalid_view_rejected(self):
        with self.assertRaises(ValueError):
            validate_view("ceiling")

    def test_default_is_rear_when_not_interactive(self):
        self.assertEqual(resolve_view(None, interactive=False), "rear")

    def test_explicit_view_kept(self):
        self.assertEqual(resolve_view("side-left"), "side-left")

    def test_interactive_prompt_by_number_and_enter(self):
        answers = iter(["8"])
        self.assertEqual(
            resolve_view(None, interactive=True,
                         input_fn=lambda _: next(answers),
                         print_fn=lambda *_: None),
            "side-right")
        self.assertEqual(
            resolve_view(None, interactive=True,
                         input_fn=lambda _: "",
                         print_fn=lambda *_: None),
            "rear")

    def test_side_and_front_warnings(self):
        self.assertTrue(any("weak for inversion" in w
                            for w in view_warnings("side-left")))
        self.assertTrue(any("face" in w for w in view_warnings("front")))
        self.assertEqual(view_warnings("rear"), [])

    def test_view_recorded_in_manifest(self):
        m = build_manifest(Convention(), "rtmpose_wholebody",
                           inputs={"camera_view": "front-oblique-left"})
        self.assertEqual(m["inputs"]["camera_view"], "front-oblique-left")

    def test_interpolate_points_midpoint(self):
        sampled = [(0.0, {"a": (0.0, 0.0)}), (1.0, {"a": (10.0, 20.0)})]
        self.assertEqual(interpolate_points(sampled, 0.5)["a"], (5.0, 10.0))
        self.assertEqual(interpolate_points(sampled, -1)["a"], (0.0, 0.0))
        self.assertEqual(interpolate_points(sampled, 2)["a"], (10.0, 20.0))


if __name__ == "__main__":
    unittest.main()
