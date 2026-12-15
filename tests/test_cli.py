import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from src.cli import main


class CliTests(unittest.TestCase):
    def run_cli(self, argv):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(argv)
        return code, buf.getvalue()

    def test_transfer_j1_exit_zero(self):
        code, out = self.run_cli(["transfer", "--idss", "8", "--vp", "-4", "--vgs", "0"])
        self.assertEqual(code, 0)
        self.assertIn("valid", out)
        self.assertIn("8.000", out)

    def test_transfer_vgs_positive_exit_two(self):
        code, out = self.run_cli(["transfer", "--idss", "8", "--vp", "-4", "--vgs", "1"])
        self.assertEqual(code, 2)
        self.assertIn("outside", out.lower())
        self.assertNotIn("ID = 8.000", out)

    def test_bias_j4_exit_zero(self):
        code, out = self.run_cli(["bias", "--vdd", "15", "--rd", "2", "--rs", "1",
                                  "--idss", "8", "--vp", "-4"])
        self.assertEqual(code, 0)
        self.assertIn("IDQ", out)
        self.assertIn("2.000", out)
        self.assertIn("OK", out)

    def test_bias_j5_warning_still_exit_zero(self):
        code, out = self.run_cli(["bias", "--vdd", "6", "--rd", "2", "--rs", "1",
                                  "--idss", "8", "--vp", "-4"])
        self.assertEqual(code, 0)
        self.assertIn("WARNING", out)
        self.assertIn("saturation model not applicable", out.lower())

    def test_curve_with_bias_args_writes_png(self):
        with tempfile.TemporaryDirectory() as d:
            out = str(Path(d) / "curve.png")
            code, text = self.run_cli(["curve", "--idss", "8", "--vp", "-4",
                                       "--points", "25", "--vdd", "15", "--rd", "2",
                                       "--rs", "1", "--output", out])
            self.assertEqual(code, 0)
            self.assertTrue(Path(out).exists())
            self.assertIn("VGS", text)

    def test_curve_j4_reports_q_point_and_ok(self):
        with tempfile.TemporaryDirectory() as d:
            out = str(Path(d) / "curve.png")
            code, text = self.run_cli(["curve", "--idss", "8", "--vp", "-4",
                                       "--points", "25", "--vdd", "15", "--rd", "2",
                                       "--rs", "1", "--output", out])
            self.assertEqual(code, 0)
            self.assertIn("Q: ID=2.000 mA, VGS=-2.000 V", text)
            self.assertIn("Q status = OK", text)

    def test_curve_j5_reports_warning(self):
        with tempfile.TemporaryDirectory() as d:
            out = str(Path(d) / "curve.png")
            code, text = self.run_cli(["curve", "--idss", "8", "--vp", "-4",
                                       "--points", "25", "--vdd", "6", "--rd", "2",
                                       "--rs", "1", "--output", out])
            self.assertEqual(code, 0)
            self.assertIn("Q status = WARNING", text)
            self.assertIn("saturation model not applicable", text.lower())

    def test_interactive_transfer_only(self):
        answers = iter(["8", "-4", "5", "n"])
        with patch("builtins.input", side_effect=answers), \
             patch("src.cli.show_transfer_curve", return_value=True) as show:
            code, out = self.run_cli(["interactive"])
        self.assertEqual(code, 0)
        self.assertIn("VGS", out)
        self.assertIn("8.000", out)
        self.assertEqual(show.call_count, 1)

    def test_interactive_j4_reports_q_point(self):
        answers = iter(["8", "-4", "201", "y", "15", "2", "1"])
        with patch("builtins.input", side_effect=answers), \
             patch("src.cli.show_transfer_curve", return_value=True):
            code, out = self.run_cli(["interactive"])
        self.assertEqual(code, 0)
        self.assertIn("Q: ID=2.000 mA, VGS=-2.000 V", out)
        self.assertIn("Q status = OK", out)

    def test_interactive_j5_warns(self):
        answers = iter(["8", "-4", "201", "y", "6", "2", "1"])
        with patch("builtins.input", side_effect=answers), \
             patch("src.cli.show_transfer_curve", return_value=True):
            code, out = self.run_cli(["interactive"])
        self.assertEqual(code, 0)
        self.assertIn("Q status = WARNING", out)
        self.assertIn("saturation model not applicable", out.lower())

    def test_interactive_invalid_vp_exits_two(self):
        answers = iter(["8", "0"])
        with patch("builtins.input", side_effect=answers), \
             patch("src.cli.show_transfer_curve", return_value=True):
            code, out = self.run_cli(["interactive"])
        self.assertEqual(code, 2)
        self.assertIn("ERROR", out)

    def test_interactive_non_numeric_exits_two(self):
        answers = iter(["abc"])
        with patch("builtins.input", side_effect=answers), \
             patch("src.cli.show_transfer_curve", return_value=True):
            code, out = self.run_cli(["interactive"])
        self.assertEqual(code, 2)
        self.assertIn("ERROR", out)

    def test_interactive_blank_required_field_exits_two(self):
        answers = iter(["", "-4"])
        with patch("builtins.input", side_effect=answers), \
             patch("src.cli.show_transfer_curve", return_value=True):
            code, out = self.run_cli(["interactive"])
        self.assertEqual(code, 2)
        self.assertIn("ERROR", out)

    def test_interactive_show_unavailable_still_exits_zero(self):
        answers = iter(["8", "-4", "5", "n"])
        with patch("builtins.input", side_effect=answers), \
             patch("src.cli.show_transfer_curve", return_value=False):
            code, out = self.run_cli(["interactive"])
        self.assertEqual(code, 0)
        self.assertIn("status", out)


if __name__ == "__main__":
    unittest.main()
