# JFET Analyzer Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reproducible Python CLI that computes N-channel JFET Shockley transfer data and a physically valid DC self-bias Q-point, with labeled plot, warnings instead of false success, and evidence in `docs/validation.md`.

**Architecture:** Four small modules under `src/`: `jfet_model.py` (transfer), `self_bias.py` (Q-point + region check), `plotting.py` (matplotlib PNG), `cli.py` (argparse + exit codes). Data flows `Input → Validate → Transfer / Self-Bias → Result + Plot → Student Verify`; units stay `mA · kΩ · V` end to end.

**Tech Stack:** Python 3.12, Standard Library (`argparse`, `math`, `unittest`, `tempfile`, `io`, `contextlib`, `unittest.mock`), `matplotlib` only for PNG. No Flask, no ngspice, no SciPy/Pandas.

**Spec:** `docs/design.md` (approved 2026-12-15), `docs/ideas.md`, authoritative handout `C:\Users\B6807757\Downloads\Lab05_JFET_Project_Design_2-2569.html`.

---

## Global Constraints

- Repository is **new** `B6807757/jfet-analyzer`; never copy from the BJT repository.
- Device is **N-channel JFET only**; `VP = VGS(off) < 0`.
- Units are **`mA`, `kΩ`, `V`** everywhere; `V = mA × kΩ`. Never mix A with kΩ or mA with Ω.
- Shockley applies only for **`VP < VGS ≤ 0`**; at **`VGS ≤ VP`** report `cutoff` with `ID≈0`; `VGS > 0` is out of Lab 05 scope.
- Self-bias root must satisfy **`VP ≤ VGS ≤ 0`**; saturation requires **`VDS ≥ VGS − VP`**. Failure → `WARNING`, never a trustworthy Q-point claim.
- Reference values: `IDSS=8 mA`, `VP=−4 V`, `VDD=15 V`, `RD=2 kΩ`, `RS=1 kΩ`; low-supply case `VDD=6 V`.
- CLI command documented and tested is exactly **`python -m src.cli ...`** from repository root; therefore `src/__init__.py` must exist.
- Exit contract: `0` for successful computation including `cutoff`/`WARNING`; `2` for invalid input or out-of-model input, with no numeric result presented as valid.
- Matplotlib optional: computation and dataset output must still work with exit `0` when it is absent.
- Do not fabricate numbers, plots, or PASS results; `docs/validation.md` records actual observed output.
- Commit each task separately with the exact messages given.

---

## Review Focus

These five cases are where a reasonable implementer could guess wrong; each is pinned by a test in the owning task.

1. Non-finite `IDSS`/`VP` (`nan`, `inf`) must be rejected, not silently computed → Task 1 `test_reject_non_finite_and_invalid_device`.
2. `points < 2` must raise instead of producing a one-point "curve" → Task 1 `test_curve_rejects_fewer_than_two_points`.
3. J4 has two algebraic roots (2 mA and 8 mA); bisection must return **2 mA** only → Task 2 `test_j4_uses_physical_root_not_discarded_root`.
4. `RS=0` must be rejected but `RD=0` allowed → Task 2 `test_rs_zero_rejected_but_rd_zero_allowed`.
5. Missing matplotlib must not make `curve` fail → Task 3 `test_missing_matplotlib_returns_none_without_error`.

---

### Task 1: Transfer model

**Files:**
- Create: `src/__init__.py`
- Create: `src/jfet_model.py`
- Test: `tests/test_jfet_model.py`

**Interfaces:**
- Consumes: nothing (first task).
- Produces:
  - `validate_device(idss_ma: float, vp_v: float) -> None` — raises `ValueError` when `IDSS<=0`, `VP>=0`, or either is non-finite.
  - `drain_current(idss_ma: float, vp_v: float, vgs_v: float) -> dict` — returns `{"vgs_v": float, "id_ma": float | None, "status": str, "message": str}` with status `valid`, `cutoff`, or `out_of_range`.
  - `transfer_curve(idss_ma: float, vp_v: float, points: int = 201) -> list[dict]` — inclusive samples from `VP` to `0`; each item has the same keys as `drain_current`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_jfet_model.py` with exactly these assertions:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest discover -s tests -p 'test_jfet_model.py' -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.jfet_model'`.

- [ ] **Step 3: Implement `src/jfet_model.py`**

Use these exact signatures and rules:

```python
def validate_device(idss_ma: float, vp_v: float) -> None: ...
def drain_current(idss_ma: float, vp_v: float, vgs_v: float) -> dict: ...
def transfer_curve(idss_ma: float, vp_v: float, points: int = 201) -> list[dict]: ...
```

Implementation decisions already fixed: `math.isfinite` checks; `VGS > 0` returns `status="out_of_range"` and `id_ma=None` **without** calling Shockley; `VGS <= VP` returns `status="cutoff"` and `id_ma=0.0`; otherwise `id_ma = idss_ma * (1 - vgs_v/vp_v)**2` with `status="valid"`; `transfer_curve` uses linear inclusive spacing `vp_v + i*(0-vp_v)/(points-1)` and rejects `points < 2`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest discover -s tests -p 'test_jfet_model.py' -v`  
Expected: 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/__init__.py src/jfet_model.py tests/test_jfet_model.py
git commit -m "feat: add JFET transfer model"
```

---

### Task 2: Self-bias solver

**Files:**
- Create: `src/self_bias.py`
- Test: `tests/test_self_bias.py`

**Interfaces:**
- Consumes: nothing directly from Task 1 (re-implements the 2-line device validation locally to keep modules independent).
- Produces:
  - `validate_bias_inputs(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> None`
  - `solve_self_bias(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> dict` returning `{"idq_ma": float, "vgsq_v": float, "vd_v": float, "vs_v": float, "vdsq_v": float, "status": "OK"|"WARNING", "message": str, "root_method": "bisection"}`.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_self_bias.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest discover -s tests -p 'test_self_bias.py' -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.self_bias'`.

- [ ] **Step 3: Implement `src/self_bias.py`**

```python
def validate_bias_inputs(vdd_v: float, rd_kohm: float, rs_kohm: float,
                         idss_ma: float, vp_v: float) -> None: ...
def solve_self_bias(vdd_v: float, rd_kohm: float, rs_kohm: float,
                    idss_ma: float, vp_v: float) -> dict: ...
```

Fixed algorithm: bisection on `ID` in `[0, abs(VP)/RS]` for 200 iterations with `f(id_) = id_ - idss_ma*(1 - id_*rs_kohm/abs(vp_v))**2`; move `lo` up when `f(mid) < 0` else move `hi` down; take midpoint as `IDQ`. Then `VGSQ = -IDQ*RS`, `VS = IDQ*RS`, `VD = VDD - IDQ*RD`, `VDS = VDD - IDQ*(RD+RS)`. Saturation passes when `VDS >= VGSQ - VP` (allow `1e-9` tolerance). `status="WARNING"` and message containing `WARNING: saturation model not applicable` when it fails; otherwise `status="OK"`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest discover -s tests -p 'test_self_bias.py' -v`  
Expected: 5 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/self_bias.py tests/test_self_bias.py
git commit -m "feat: add self-bias solver with region check"
```

---

### Task 3: Plotting

**Files:**
- Create: `src/plotting.py`
- Create: `outputs/.gitkeep`
- Test: `tests/test_plotting.py`

**Interfaces:**
- Consumes: dataset list from `transfer_curve(...)`; optional dict from `solve_self_bias(...)`.
- Produces: `plot_transfer_curve(dataset: list[dict], output_path: str = "outputs/transfer_curve.png", q_point: dict | None = None) -> str | None` — returns the written path, or `None` when matplotlib is unavailable.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_plotting.py`:

```python
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.jfet_model import transfer_curve
from src.plotting import plot_transfer_curve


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
            result = plot_transfer_curve(data, "outputs/transfer_curve.png")
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest discover -s tests -p 'test_plotting.py' -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.plotting'`.

- [ ] **Step 3: Implement `src/plotting.py`**

Import matplotlib lazily inside `plot_transfer_curve` inside `try/except ImportError`. On failure, return `None` and print `matplotlib not available; skipping PNG. Install with: python -m pip install matplotlib`. On success: create parent directory, plot `x=[p["vgs_v"]]`, `y=[p["id_ma"]]` (skip `None`), set xlabel `VGS (V)`, ylabel `ID (mA)`, title `N-channel JFET Transfer Characteristic`, grid, and if `q_point` is not None plot one marker at `(vgsq_v, idq_ma)` labeled `Q`. Save to `output_path` and return it.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest discover -s tests -p 'test_plotting.py' -v`  
Expected: 2 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add src/plotting.py outputs/.gitkeep tests/test_plotting.py
git commit -m "feat: add labeled transfer curve plot"
```

---

### Task 4: CLI and exit codes

**Files:**
- Create: `src/cli.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `drain_current`, `transfer_curve`, `solve_self_bias`, `plot_transfer_curve`.
- Produces: `main(argv: list[str] | None = None) -> int`; subcommands `transfer`, `curve`, `bias` with the exact flags shown in the tests.

- [ ] **Step 1: Write the failing tests**

Create `tests/test_cli.py`:

```python
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `python -m unittest discover -s tests -p 'test_cli.py' -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'src.cli'`.

- [ ] **Step 3: Implement `src/cli.py` with `main(argv=None) -> int`**

Fixed behavior: use `argparse` subparsers `transfer`, `curve`, `bias`; all numeric flags are floats except `--points` (int) and `--output` (str, default `outputs/transfer_curve.png`). Print one row per transfer point as `VGS = ... V | ID = ... mA | status = ...`. For `transfer`, if `status == "out_of_range"` print the message and return `2`; otherwise return `0`. For `bias`, print `IDQ`, `VGSQ`, `VD`, `VS`, `VDSQ`, `status`, and `message`; return `2` only on a caught `ValueError`, otherwise `0`. For `curve`, call `transfer_curve`, print dataset summary containing the header `VGS`, call `plot_transfer_curve` with `output_path`; when `--vdd`, `--rd`, `--rs` are all supplied call `solve_self_bias` and pass its dict as `q_point`; return `2` only on caught `ValueError`; if plotting returns `None`, still return `0`. Add `if __name__ == "__main__": raise SystemExit(main())`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `python -m unittest discover -s tests -p 'test_cli.py' -v`  
Expected: 5 tests PASS.

- [ ] **Step 5: Verify the documented module invocation manually**

Run: `python -m src.cli transfer --idss 8 --vp -4 --vgs 0`  
Expected: prints `ID = 8.000 mA`, exit code `0`.

- [ ] **Step 6: Commit**

```bash
git add src/cli.py tests/test_cli.py
git commit -m "feat: add JFET analyzer CLI"
```

---

### Task 5: README, validation evidence, and full suite

**Files:**
- Create: `README.md`
- Create: `docs/validation.md`
- Modify: `outputs/transfer_curve.png` (generated by the documented command)

**Interfaces:**
- Consumes: all four modules and the CLI.
- Produces: reproducible instructions and six-row evidence table J1–J6 with at least one manual Transfer substitution and one manual Self-Bias substitution.

- [ ] **Step 1: Run the full suite before writing claims**

Run: `python -m unittest discover -s tests -v`  
Expected: 19 tests PASS (7 + 5 + 2 + 5). If any FAIL, fix it before continuing.

- [ ] **Step 2: Generate the real plot used as evidence**

Run: `python -m src.cli curve --idss 8 --vp -4 --points 201 --vdd 15 --rd 2 --rs 1 --output outputs/transfer_curve.png`  
Expected: file `outputs/transfer_curve.png` exists and is non-empty.

- [ ] **Step 3: Write `README.md`**

Include: project purpose (DC-only per Lab 05 scope), requirements Python 3.12 + `python -m pip install matplotlib`, clone/run commands from repo root, the three subcommand examples above, note that units are `mA/kΩ/V`, note that J5 shows a WARNING, repository URL `https://github.com/B6807757/jfet-analyzer`, and a short “Out of scope” list copied from `docs/design.md`.

- [ ] **Step 4: Write `docs/validation.md`**

Include a table with columns `Case | Input | Expected | Observed (actual output) | PASS/FAIL` for J1–J6 using the exact inputs from `docs/design.md` §10. Add manual substitutions:

- Transfer J3: `ID = 8*(1 − (−2)/(−4))² = 8*(0.5)² = 2.000 mA`
- Self-bias J4: solving `ID = 8*(1 − ID*1/4)²` gives algebraic roots `8 mA` (rejected: `VGS=−8 V < VP`) and `2 mA` (kept: `VGS=−2 V`); then `VDS = 15 − 2*(2+1) = 9 V ≥ VGS−VP = 2 V`.

Record the actual command lines and observed numbers from Steps 1–2. Mark PASS only where observed matches expected.

- [ ] **Step 5: Commit**

```bash
git add README.md docs/validation.md outputs/transfer_curve.png
git commit -m "docs: add README and validation evidence"
```

---

### Task 6: Publish to GitHub

**Files:**
- Modify: nothing (verify and push only).

**Interfaces:**
- Consumes: committed working tree from Tasks 1–5.
- Produces: pushed `main` on `origin`, and the final SHA reported to the user for Moodle.

- [ ] **Step 1: Verify working tree and remote**

Run: `git status -sb` and `git remote -v`  
Expected: clean tree on `main`; `origin` points to `https://github.com/B6807757/jfet-analyzer.git`.

- [ ] **Step 2: Push**

Run: `git push -u origin main`  
Expected: success; no rejected/non-fast-forward error.

- [ ] **Step 3: Verify the pushed SHA matches local**

Run: `git rev-parse HEAD` then `git ls-remote origin refs/heads/main`  
Expected: identical SHA. Report `https://github.com/B6807757/jfet-analyzer` and that SHA to the user.

- [ ] **Step 4: Final verification before claiming done**

Run: `python -m unittest discover -s tests -v`  
Expected: 19 tests PASS after the push, confirming the pushed tree is the tested tree.
