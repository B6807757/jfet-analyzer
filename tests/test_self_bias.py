import unittest

from src.self_bias import solve_self_bias, validate_bias_inputs


class SelfBiasTests(unittest.TestCase):
    def test_j4_uses_physical_root_not_discarded_root(self):
        r = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=9)
        self.assertAlmostEqual(r["vgsq_v"], -2.0, places=9)
        self.assertAlmostEqual(r["vdsq_v"], 9.0, places=9)
        self.assertAlmostEqual(r["vd_v"], 11.0, places=9)
        self.assertAlmostEqual(r["vs_v"], 2.0, places=9)
        self.assertEqual(r["status"], "OK")
        self.assertEqual(r["root_method"], "bisection")
        self.assertNotAlmostEqual(r["idq_ma"], 8.0, places=3)

    def test_j5_low_supply_warns(self):
        r = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=9)
        self.assertAlmostEqual(r["vdsq_v"], 0.0, places=9)
        self.assertEqual(r["status"], "WARNING")
        self.assertIn("saturation model not applicable", r["message"].lower())

    def test_rs_zero_rejected_but_rd_zero_allowed(self):
        with self.assertRaises(ValueError):
            validate_bias_inputs(15.0, 2.0, 0.0, 8.0, -4.0)
        r = solve_self_bias(15.0, 0.0, 1.0, 8.0, -4.0)
        self.assertEqual(r["status"], "OK")
        self.assertAlmostEqual(r["idq_ma"], 2.0, places=9)

    def test_vp_positive_rejected(self):
        with self.assertRaises(ValueError):
            validate_bias_inputs(15.0, 2.0, 1.0, 8.0, 0.0)

    def test_vdd_non_positive_rejected(self):
        with self.assertRaises(ValueError):
            validate_bias_inputs(0.0, 2.0, 1.0, 8.0, -4.0)


if __name__ == "__main__":
    unittest.main()
