import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cai_gait.cameras import (
    CameraAssignment, CameraSetup, multi_camera, parse_camera_spec,
    resolve_camera_setup, single_camera,
)
from cai_gait.convention import Convention
from cai_gait.manifest import build_manifest


class TestSingleCamera(unittest.TestCase):
    def test_single_tracks_both_legs_no_leg_question(self):
        prompts = []
        setup = resolve_camera_setup(
            camera_count=1, interactive=True,
            input_fn=lambda prompt: prompts.append(prompt) or "",
            print_fn=lambda *_: None)
        self.assertTrue(setup.is_single)
        self.assertEqual(setup.cameras[0].view, "rear")
        self.assertEqual(setup.cameras[0].focus_leg, "both")
        # Only the position was asked — never right/left assignment.
        self.assertEqual(len(prompts), 1)
        self.assertNotIn("right", prompts[0].lower())
        self.assertNotIn("left", prompts[0].lower())
        self.assertEqual(setup.camera_for_leg("left").camera_id, "camera-1")
        self.assertEqual(setup.camera_for_leg("right").camera_id, "camera-1")

    def test_single_explicit_view(self):
        setup = resolve_camera_setup(camera_count=1, view="front")
        self.assertEqual(setup.cameras[0].view, "front")
        self.assertEqual(setup.to_dict()["leg_assignment"],
                         {"left": "camera-1", "right": "camera-1"})

    def test_single_rejects_one_leg_focus(self):
        with self.assertRaises(ValueError):
            CameraSetup((CameraAssignment("c1", "rear", "right"),))


class TestMultiCamera(unittest.TestCase):
    def test_defaults_assign_each_leg_its_own_camera(self):
        setup = resolve_camera_setup(camera_count=2)
        self.assertFalse(setup.is_single)
        self.assertEqual(setup.camera_for_leg("left").view,
                         "rear-oblique-left")
        self.assertEqual(setup.camera_for_leg("right").view,
                         "rear-oblique-right")
        self.assertEqual(setup.to_dict()["leg_assignment"],
                         {"left": "camera-left", "right": "camera-right"})

    def test_each_camera_position_selectable(self):
        setup = multi_camera(right_view="side-right", left_view="front")
        self.assertEqual(setup.camera_for_leg("right").view, "side-right")
        self.assertEqual(setup.camera_for_leg("left").view, "front")

    def test_interactive_prompts_per_leg(self):
        answers = iter(["1", "4"])  # left=rear, right=front
        setup = resolve_camera_setup(
            camera_count=2, interactive=True,
            input_fn=lambda _: next(answers), print_fn=lambda *_: None)
        self.assertEqual(setup.camera_for_leg("left").view, "rear")
        self.assertEqual(setup.camera_for_leg("right").view, "front")

    def test_multi_must_cover_both_legs(self):
        with self.assertRaises(ValueError):
            CameraSetup((
                CameraAssignment("a", "rear", "right"),
                CameraAssignment("b", "front", "right"),
            ))
        with self.assertRaises(ValueError):
            CameraSetup((
                CameraAssignment("a", "rear", "both"),
                CameraAssignment("b", "front", "left"),
            ))

    def test_specs_and_manifest_recording(self):
        setup = resolve_camera_setup(specs=[
            "camL=rear-oblique-left:left",
            "camR=rear-oblique-right:right",
        ])
        self.assertEqual(parse_camera_spec("c1=rear").focus_leg, "both")
        manifest = build_manifest(
            Convention(), "rtmpose_wholebody",
            inputs={"camera_setup": setup.to_dict()})
        recorded = manifest["inputs"]["camera_setup"]
        self.assertEqual(recorded["mode"], "multi")
        self.assertEqual(recorded["leg_assignment"],
                         {"left": "camL", "right": "camR"})
        self.assertEqual(
            {c["camera_id"]: c["view"] for c in recorded["cameras"]},
            {"camL": "rear-oblique-left", "camR": "rear-oblique-right"})

    def test_invalid_view_and_duplicate_ids_rejected(self):
        with self.assertRaises(ValueError):
            CameraAssignment("c1", "ceiling", "both")
        with self.assertRaises(ValueError):
            CameraSetup((
                CameraAssignment("a", "rear", "left"),
                CameraAssignment("a", "rear", "right"),
            ))


if __name__ == "__main__":
    unittest.main()
