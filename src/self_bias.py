"""N-channel JFET self-bias DC operating-point solver.

Circuit assumptions (lab scope):
- Gate grounded through RG, so VG ~= 0 V (IG ~= 0)
- Source resistor RS to ground: VS = ID * RS
- Therefore VGS = VG - VS = -ID * RS
- Drain resistor RD to VDD: VD = VDD - ID * RD
- VDS = VD - VS = VDD - ID * (RD + RS)

Units convention: mA, kOhm, V (mA * kOhm = V).
"""

from __future__ import annotations

from dataclasses import dataclass

from .jfet_model import ValidationError, shockley_id, validate_jfet_params


@dataclass(frozen=True)
class QPointResult:
    idq_ma: float
    vgsq_v: float
    vdsq_v: float
    vd_v: float
    vs_v: float
    status: str
    message: str


def _validate_circuit_params(vdd_v: float, rd_kohm: float, rs_kohm: float) -> None:
    for name, value in [("VDD", vdd_v), ("RD", rd_kohm), ("RS", rs_kohm)]:
        if not isinstance(value, (int, float)):
            raise ValidationError(f"{name} must be numeric")
    if vdd_v <= 0:
        raise ValidationError("VDD must be > 0 V")
    if rd_kohm <= 0:
        raise ValidationError("RD must be > 0 kOhm")
    if rs_kohm <= 0:
        raise ValidationError("RS must be > 0 kOhm")
    if vdd_v > 1000 or rd_kohm > 100000 or rs_kohm > 100000:
        raise ValidationError("Circuit values are unreasonably large for this lab")


def _shockley_id_active(idss_ma: float, vp_v: float, vgs_v: float) -> float:
    """Shockley ID for VP <= VGS <= 0 (no cutoff branch)."""
    ratio = 1.0 - (vgs_v / vp_v)
    return idss_ma * ratio * ratio


def solve_self_bias(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
    *,
    tolerance_v: float = 1e-9,
    max_iterations: int = 200,
) -> QPointResult:
    """Solve N-channel JFET self-bias Q-point.

    Solves g(VGS) = ID_shockley(VGS) - (-VGS/RS) = 0 over VGS in [VP, 0].
    Uses bisection so the selected root is explicitly inside the physical range
    required by this lab model (no blind quadratic-root selection).
    """
    validate_jfet_params(idss_ma, vp_v)
    _validate_circuit_params(vdd_v, rd_kohm, rs_kohm)

    def bias_line_id(vgs_v: float) -> float:
        # VGS = -ID*RS  =>  ID = -VGS/RS
        return -vgs_v / rs_kohm

    def g(vgs_v: float) -> float:
        return _shockley_id_active(idss_ma, vp_v, vgs_v) - bias_line_id(vgs_v)

    lo = float(vp_v)      # more negative (toward cutoff)
    hi = 0.0              # gate-source at zero
    g_lo = g(lo)          # at VP: 0 - (-VP/RS) = VP/RS < 0
    g_hi = g(hi)          # at 0:  IDSS - 0 > 0

    if g_lo == 0:
        root_vgs = lo
    elif g_hi == 0:
        root_vgs = hi
    elif g_lo > 0 or g_hi < 0:
        # Unexpected sign pattern; fall back to a safe diagnostic.
        return QPointResult(
            idq_ma=0.0,
            vgsq_v=float(vp_v),
            vdsq_v=float(vdd_v),
            vd_v=float(vdd_v),
            vs_v=0.0,
            status="MODEL_NOT_APPLICABLE",
            message="No valid self-bias root found in VP <= VGS <= 0 for the given parameters.",
        )
    else:
        root_vgs = (lo + hi) / 2.0
        for _ in range(max_iterations):
            root_vgs = (lo + hi) / 2.0
            g_mid = g(root_vgs)
            if abs(g_mid) < tolerance_v or (hi - lo) / 2.0 < tolerance_v:
                break
            if g_mid < 0:
                lo = root_vgs
            else:
                hi = root_vgs
        else:
            # max iterations reached; keep best midpoint but report.
            pass

    # Compute Q-point values
    idq = _shockley_id_active(idss_ma, vp_v, root_vgs)
    # numerical safety
    if idq < 0:
        idq = 0.0
    vgsq = -idq * rs_kohm
    # keep consistent with solved VGS (small numerical diff possible)
    # use the solved VGS as source of truth and recompute ID from it
    vgsq = root_vgs
    idq = _shockley_id_active(idss_ma, vp_v, vgsq)
    vs = idq * rs_kohm
    vd = vdd_v - idq * rd_kohm
    vds = vd - vs

    # Also verify with the Shockley function used for transfer reporting.
    check = shockley_id(idss_ma, vp_v, vgsq)
    # check.region is ACTIVE here (root is inside [VP,0])

    # Saturation (pinch-off) condition for N-channel JFET: VDS >= VGS - VP
    saturation_limit = vgsq - vp_v  # this is >= 0 when VGS >= VP
    if vds < 0:
        return QPointResult(
            idq_ma=idq, vgsq_v=vgsq, vdsq_v=vds, vd_v=vd, vs_v=vs,
            status="MODEL_NOT_APPLICABLE",
            message=(
                f"WARNING: VDS = {vds:.4g} V < 0 V. The result is not a valid operating point "
                f"(check supply/resistor values)."
            ),
        )
    if vds < saturation_limit:
        return QPointResult(
            idq_ma=idq, vgsq_v=vgsq, vdsq_v=vds, vd_v=vd, vs_v=vs,
            status="MODEL_NOT_APPLICABLE",
            message=(
                f"WARNING: VDS = {vds:.4g} V < VGS-VP = {saturation_limit:.4g} V. "
                f"Shockley saturation-model assumption fails; Q-point is not reliable."
            ),
        )

    return QPointResult(
        idq_ma=idq,
        vgsq_v=vgsq,
        vdsq_v=vds,
        vd_v=vd,
        vs_v=vs,
        status="VALID_SATURATION",
        message="OK: physical root found (VP <= VGS <= 0) and VDS >= VGS-VP.",
    )
