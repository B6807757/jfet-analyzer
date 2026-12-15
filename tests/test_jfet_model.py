import math
import unittest

from src.jfet_model import drain_current, transfer_curve, validate_device


class TransferTests(unittest.TestCase):
    def test_j1_vgs_zero_returns_idss(self):
        r = drain_current(8.0, -4.0, 0.0)
        self.assertEqual(r["status"], "valid")
        self.assertAlmostEqual(r["id_ma"], 8.0, places=9)

    def test_j2_vgs_equal_vp_is_cutoff(self):
        r = drain_current(8.0, -4.0, -4.0)
        self.assertEqual(r["status"], "cutoff")
        self.assertAlmostEqual(r["id_ma"], 0.0, places=9)

    def test_j3_vgs_minus_two(self):
        r = drain_current(8.0, -4.0, -2.0)
        self.assertEqual(r["status"], "valid")
        self.assertAlmostEqual(r["id_ma"], 2.0, places=9)  # 8*(1-(-2/-4))^2

    def test_j6_vgs_positive_is_out_of_range(self):
        r = drain_current(8.0, -4.0, 1.0)
        self.assertEqual(r["status"], "out_of_range")
        self.assertIsNone(r["id_ma"])
        self.assertIn("outside", r["message"].lower())

    def test_reject_non_finite_and_invalid_device(self):
        with self.assertRaises(ValueError):
            validate_device(float("nan"), -4.0)
        with self.assertRaises(ValueError):
            validate_device(8.0, float("inf"))
        with self.assertRaises(ValueError):
            validate_device(8.0, 0.0)

    def test_curve_endpoints_and_count(self):
        pts = transfer_curve(8.0, -4.0, points=5)
        self.assertEqual(len(pts), 5)
        self.assertAlmostEqual(pts[0]["vgs_v"], -4.0)
        self.assertEqual(pts[0]["status"], "cutoff")
        self.assertAlmostEqual(pts[-1]["vgs_v"], 0.0)
        self.assertAlmostEqual(pts[-1]["id_ma"], 8.0, places=9)

    def test_curve_rejects_fewer_than_two_points(self):
        with self.assertRaises(ValueError):
            transfer_curve(8.0, -4.0, points=1)


if __name__ == "__main__":
    unittest.main()
