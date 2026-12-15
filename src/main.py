"""CLI entry point for JFET Analyzer.

Run from repo root:
    python -m src.main
    python -m src.main --idss 8 --vp -4 --vdd 15 --rd 2 --rs 1
    python -m src.main --idss 8 --vp -4 --vdd 6 --rd 2 --rs 1
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # safe for terminals without GUI backend
import matplotlib.pyplot as plt

from .jfet_model import ValidationError, generate_transfer_curve, shockley_id
from .self_bias import solve_self_bias


def format_ma(value: float) -> str:
    return f"{value:8.4f} mA"


def format_v(value: float) -> str:
    return f"{value:8.4f} V"


def print_transfer_summary(idss_ma: float, vp_v: float) -> None:
    print("=== Transfer Characteristic (Shockley) ===")
    print(f"Input: IDSS = {idss_ma:g} mA, VP = {vp_v:g} V, sweep VGS: {vp_v:g} V to 0 V")
    print("Model: ID = IDSS * (1 - VGS/VP)^2   (valid when VP <= VGS <= 0)")
    print()
    sample_vgs = [0.0, vp_v / 2.0, vp_v]
    print(f"{'VGS (V)':>10} {'ID (mA)':>12} {'Region':>10}")
    print("-" * 36)
    for vgs in sample_vgs:
        p = shockley_id(idss_ma, vp_v, vgs)
        print(f"{p.vgs_v:10.4g} {p.id_ma:12.6g} {p.region:>10}")
    print()


def save_transfer_plot(idss_ma: float, vp_v: float, out_path: Path) -> Path:
    curve = generate_transfer_curve(idss_ma, vp_v, points=121)
    vgs = [p.vgs_v for p in curve]
    ids = [p.id_ma for p in curve]

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(vgs, ids, color="#1f6aa5", linewidth=2, label="Shockley curve")
    ax.scatter([0, vp_v / 2, vp_v], [shockley_id(idss_ma, vp_v, v).id_ma for v in [0, vp_v / 2, vp_v]],
               color="#c0392b", zorder=3, label="Sample points")
    ax.set_title("N-channel JFET Transfer Characteristic")
    ax.set_xlabel("VGS (V)")
    ax.set_ylabel("ID (mA)")
    ax.grid(True, alpha=0.3)
    ax.legend()
    ax.axhline(0, color="black", linewidth=0.8)
    ax.axvline(0, color="black", linewidth=0.8)
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=160)
    plt.close(fig)
    return out_path


def print_qpoint(vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> None:
    print("=== Self-Bias Q-Point ===")
    print(
        "Input: "
        f"VDD={vdd_v:g} V, RD={rd_kohm:g} kOhm, RS={rs_kohm:g} kOhm, "
        f"IDSS={idss_ma:g} mA, VP={vp_v:g} V"
    )
    print("Equations: VGS = -ID*RS,  VDS = VDD - ID*(RD+RS),  saturation needs VDS >= VGS-VP")
    result = solve_self_bias(vdd_v, rd_kohm, rs_kohm, idss_ma, vp_v)
    print(f"IDQ  = {format_ma(result.idq_ma)}")
    print(f"VGSQ = {format_v(result.vgsq_v)}")
    print(f"VDSQ = {format_v(result.vdsq_v)}")
    print(f"VD   = {format_v(result.vd_v)}")
    print(f"VS   = {format_v(result.vs_v)}")
    print(f"Status: {result.status}")
    print(result.message)
    print()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="N-channel JFET Analyzer (transfer curve + self-bias Q-point)")
    parser.add_argument("--idss", type=float, default=8.0, help="IDSS in mA (default: 8)")
    parser.add_argument("--vp", type=float, default=-4.0, help="VP/VGS(off) in V, negative for N-channel (default: -4)")
    parser.add_argument("--vdd", type=float, default=15.0, help="VDD in V (default: 15)")
    parser.add_argument("--rd", type=float, default=2.0, help="RD in kOhm (default: 2)")
    parser.add_argument("--rs", type=float, default=1.0, help="RS in kOhm (default: 1)")
    parser.add_argument("--out", default="outputs/transfer_curve.png", help="Output plot path")
    parser.add_argument("--no-plot", action="store_true", help="Skip plot generation")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        print_transfer_summary(args.idss, args.vp)
        print_qpoint(args.vdd, args.rd, args.rs, args.idss, args.vp)
        if not args.no_plot:
            out = save_transfer_plot(args.idss, args.vp, Path(args.out))
            print(f"Saved transfer curve plot: {out}")
    except ValidationError as exc:
        print(f"INPUT ERROR: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
