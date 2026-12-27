import math
import unittest

from cai_gait.convention import Convention
from cai_gait.geometry import (
    compose_euler_deg, decompose_euler_deg, frontal_plane_angle_deg,
    relative_euler_deg, segment_frame,
)


def foot_points(angle_deg, mirror=False):
    """Lateral/medial points with medial border raised by angle (y-up).

    Right foot, posterior view: lateral at +x, medial at -x.
    Mirrored = left foot.
    """
    dy = 0.20 * math.tan(math.radians(angle_deg))
    lateral, medial = (0.10, 0.0), (-0.10, dy)
    if mirror:
        lateral, medial = (-lateral[0], lateral[1]), (-medial[0], medial[1])
    return lateral, medial


class TestFrontalAngle(unittest.TestCase):
    def test_inversion_positive(self):
        lateral, medial = foot_points(8.0)
        angle = frontal_plane_angle_deg((0, 1), (0, 0), lateral, medial)
        self.assertAlmostEqual(angle, 8.0, places=6)

    def test_eversion_negative(self):
        lateral, medial = foot_points(-5.0)
        angle = frontal_plane_angle_deg((0, 1), (0, 0), lateral, medial)
        self.assertAlmostEqual(angle, -5.0, places=6)

    def test_left_right_mirroring_same_angle(self):
        for mirror in (False, True):
            lateral, medial = foot_points(8.0, mirror=mirror)
            angle = frontal_plane_angle_deg((0, 1), (0, 0), lateral, medial)
            self.assertAlmostEqual(angle, 8.0, places=6)

    def test_shank_tilt_subtracted(self):
        # Shank leaning 3 deg toward medial side reduces relative angle.
        lateral, medial = foot_points(8.0)
        proximal = (-math.tan(math.radians(3.0)), 1.0)  # toward -x = medial (right foot)
        angle = frontal_plane_angle_deg(proximal, (0, 0), lateral, medial)
        self.assertAlmostEqual(angle, 5.0, places=6)

    def test_convention_sign_flip(self):
        lateral, medial = foot_points(8.0)
        flipped = Convention(inversion_positive=False)
        angle = frontal_plane_angle_deg((0, 1), (0, 0), lateral, medial, flipped)
        self.assertAlmostEqual(angle, -8.0, places=6)

    def test_calibration_offset(self):
        lateral, medial = foot_points(8.0)
        conv = Convention(calibration_offset_deg=2.0)
        angle = frontal_plane_angle_deg((0, 1), (0, 0), lateral, medial, conv)
        self.assertAlmostEqual(angle, 6.0, places=6)


class TestEuler(unittest.TestCase):
    def test_roundtrip_all_sequences(self):
        for seq in ("XYZ", "XZY", "YXZ", "YZX", "ZXY", "ZYX"):
            angles = (10.0, -20.0, 5.0)
            rotation = compose_euler_deg(seq, angles)
            recovered = decompose_euler_deg(rotation, seq)
            for expected, got in zip(angles, recovered):
                self.assertAlmostEqual(expected, got, places=6, msg=seq)

    def test_relative_frontal_component(self):
        shank = segment_frame((1, 0, 0), (0, 1, 0))
        # Shoe frame rotated +8 deg about X relative to shank.
        rot = compose_euler_deg("XYZ", (8.0, 0.0, 0.0))
        shoe_cols = tuple(tuple(rot[r][c] for r in range(3)) for c in range(3))
        result = relative_euler_deg(shank, shoe_cols)
        self.assertAlmostEqual(result["frontal"], 8.0, places=6)


if __name__ == "__main__":
    unittest.main()
