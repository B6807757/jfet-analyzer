"""N-channel JFET DC self-bias solver (Lab 05, DC only)."""

import math


def validate_bias_inputs(vdd_v: float, rd_kohm: float, rs_kohm: float,
                         idss_ma: float, vp_v: float) -> None:
    """Validate every bias input and reject values outside the model."""
    values = (vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("All inputs must be finite numbers")
    if idss_ma <= 0:
        raise ValueError("IDSS must be greater than 0 mA")
    if vp_v >= 0:
        raise ValueError("VP must be less than 0 V for an N-channel JFET")
    if vdd_v <= 0:
        raise ValueError("VDD must be greater than 0 V")
    if rd_kohm < 0:
        raise ValueError("RD must be 0 kOhm or greater")
    if rs_kohm <= 0:
        raise ValueError("RS must be greater than 0 kOhm")


def solve_self_bias(vdd_v: float, rd_kohm: float, rs_kohm: float,
                    idss_ma: float, vp_v: float) -> dict:
    """Solve VGS = -ID*RS together with Shockley using bisection."""
    validate_bias_inputs(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)

    lo = 0.0
    hi = abs(vp_v) / rs_kohm
    for _ in range(200):
        mid = (lo + hi) / 2.0
        residual = mid - idss_ma * (1.0 - mid * rs_kohm / abs(vp_v)) ** 2
        if residual < 0:
            lo = mid
        else:
            hi = mid

    idq_ma = (lo + hi) / 2.0
    vgsq_v = -idq_ma * rs_kohm
    vs_v = idq_ma * rs_kohm
    vd_v = vdd_v - idq_ma * rd_kohm
    vdsq_v = vdd_v - idq_ma * (rd_kohm + rs_kohm)

    saturation_limit_v = vgsq_v - vp_v
    saturation_ok = vdsq_v >= saturation_limit_v - 1e-9
    if saturation_ok:
        status = "OK"
        message = "Q-point is in saturation"
    else:
        status = "WARNING"
        message = "WARNING: saturation model not applicable (VDS < VGS - VP)"

    return {
        "idq_ma": idq_ma,
        "vgsq_v": vgsq_v,
        "vd_v": vd_v,
        "vs_v": vs_v,
        "vdsq_v": vdsq_v,
        "status": status,
        "message": message,
        "root_method": "bisection",
    }
