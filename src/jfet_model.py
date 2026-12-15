"""N-channel JFET transfer model (Lab 05, DC only)."""

import math


def validate_device(idss_ma: float, vp_v: float) -> None:
    """Validate the two device parameters shared by every calculation."""
    if not math.isfinite(idss_ma) or not math.isfinite(vp_v):
        raise ValueError("IDSS and VP must be finite numbers")
    if idss_ma <= 0:
        raise ValueError("IDSS must be greater than 0 mA")
    if vp_v >= 0:
        raise ValueError("VP must be less than 0 V for an N-channel JFET")


def drain_current(idss_ma: float, vp_v: float, vgs_v: float) -> dict:
    """Return ID and a model status for one VGS value. Units: mA and V."""
    validate_device(idss_ma, vp_v)
    if not math.isfinite(vgs_v):
        raise ValueError("VGS must be a finite number")

    if vgs_v > 0:
        return {
            "vgs_v": vgs_v,
            "id_ma": None,
            "status": "out_of_range",
            "message": "VGS > 0 V is outside Lab 05 scope; gate forward bias is not modeled",
        }

    if vgs_v <= vp_v:
        return {
            "vgs_v": vgs_v,
            "id_ma": 0.0,
            "status": "cutoff",
            "message": "VGS <= VP: JFET is in cutoff",
        }

    id_ma = idss_ma * (1.0 - vgs_v / vp_v) ** 2
    return {
        "vgs_v": vgs_v,
        "id_ma": id_ma,
        "status": "valid",
        "message": "Shockley model valid",
    }


def transfer_curve(idss_ma: float, vp_v: float, points: int = 201) -> list[dict]:
    """Return inclusive samples from VP to 0 V with ID in mA."""
    validate_device(idss_ma, vp_v)
    if points < 2:
        raise ValueError("points must be at least 2")

    step = (0.0 - vp_v) / (points - 1)
    return [drain_current(idss_ma, vp_v, vp_v + i * step) for i in range(points)]
