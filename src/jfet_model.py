"""N-channel JFET transfer characteristic (Shockley model).

Units convention (used consistently across the project):
- current: mA
- voltage: V
- resistance: kOhm
This is convenient because mA * kOhm = V.
"""

from __future__ import annotations

from dataclasses import dataclass


class ValidationError(ValueError):
    """Input is invalid (wrong sign/range/unit assumption)."""


@dataclass(frozen=True)
class TransferPoint:
    vgs_v: float
    id_ma: float
    region: str  # "ACTIVE" or "CUTOFF"


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    """Validate JFET parameters for this lab's N-channel Shockley model."""
    if not isinstance(idss_ma, (int, float)) or not isinstance(vp_v, (int, float)):
        raise ValidationError("IDSS and VP must be numeric")
    if idss_ma <= 0:
        raise ValidationError("IDSS must be > 0 mA")
    if vp_v >= 0:
        raise ValidationError("VP must be < 0 V for an N-channel JFET (use VGS(off), e.g. -4 V)")
    # physical sanity limits for this educational tool
    if idss_ma > 1000:
        raise ValidationError("IDSS is unreasonably large for this lab (> 1000 mA)")
    if vp_v < -100:
        raise ValidationError("VP is unreasonably negative for this lab (< -100 V)")


def shockley_id(idss_ma: float, vp_v: float, vgs_v: float) -> TransferPoint:
    """Compute drain current using Shockley equation.

    Model: ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0
           ID = 0 for VGS <= VP (cutoff)
           VGS > 0 is outside this lab's model scope.
    """
    validate_jfet_params(idss_ma, vp_v)
    if not isinstance(vgs_v, (int, float)):
        raise ValidationError("VGS must be numeric")
    if vgs_v > 0:
        raise ValidationError("VGS > 0 V is outside this lab scope (N-channel self-bias uses VGS <= 0)")
    if vgs_v < vp_v - 100:
        raise ValidationError("VGS is unreasonably negative")

    if vgs_v <= vp_v:
        return TransferPoint(vgs_v=float(vgs_v), id_ma=0.0, region="CUTOFF")

    # VP <= VGS <= 0: Shockley equation
    ratio = 1.0 - (float(vgs_v) / float(vp_v))
    id_ma = float(idss_ma) * ratio * ratio
    # guard tiny negative floating noise
    if id_ma < 0 and id_ma > -1e-12:
        id_ma = 0.0
    return TransferPoint(vgs_v=float(vgs_v), id_ma=id_ma, region="ACTIVE")


def generate_transfer_curve(idss_ma: float, vp_v: float, points: int = 101) -> list[TransferPoint]:
    """Generate transfer-curve points from VP to 0 V (inclusive).

    Uses an explicit loop so the calculation is easy to inspect.
    """
    validate_jfet_params(idss_ma, vp_v)
    if not isinstance(points, int) or points < 2:
        raise ValidationError("points must be an integer >= 2")
    if points > 10000:
        raise ValidationError("points is too large")

    curve: list[TransferPoint] = []
    step = (0.0 - float(vp_v)) / (points - 1)
    for i in range(points):
        vgs = float(vp_v) + i * step
        # clamp last point to exactly 0.0 to avoid float drift
        if i == points - 1:
            vgs = 0.0
        curve.append(shockley_id(idss_ma, vp_v, vgs))
    return curve
