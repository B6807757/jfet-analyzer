import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from src.jfet_model import transfer_curve
from src.plotting import plot_transfer_curve, show_transfer_curve


class PlottingTests(unittest.TestCase):
    def test_writes_png_with_optional_q_point(self):
        data = transfer_curve(8.0, -4.0, points=25)
        with tempfile.TemporaryDirectory() as d:
            out = str(Path(d) / "curve.png")
            result = plot_transfer_curve(data, out, q_point={"idq_ma": 2.0, "vgsq_v": -2.0})
            self.assertEqual(result, out)
            self.assertGreater(Path(out).stat().st_size, 0)

    def test_missing_matplotlib_returns_none_without_error(self):
        data = transfer_curve(8.0, -4.0, points=5)
        with patch.dict(sys.modules, {"matplotlib": None, "matplotlib.pyplot": None}):
            with redirect_stdout(io.StringIO()):
                result = plot_transfer_curve(data, "outputs/transfer_curve.png")
        self.assertIsNone(result)

    def test_show_transfer_curve_calls_show_once(self):
        data = transfer_curve(8.0, -4.0, points=5)
        with patch("matplotlib.pyplot.show") as show:
            result = show_transfer_curve(
                data, {"idq_ma": 2.0, "vgsq_v": -2.0, "status": "OK"}
            )
        self.assertTrue(result)
        self.assertEqual(show.call_count, 1)

    def test_show_missing_matplotlib_returns_false(self):
        data = transfer_curve(8.0, -4.0, points=5)
        with patch.dict(sys.modules, {"matplotlib": None, "matplotlib.pyplot": None}):
            with redirect_stdout(io.StringIO()):
                result = show_transfer_curve(data)
        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
