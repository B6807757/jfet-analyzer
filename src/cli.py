"""Command-line interface for the Lab 05 JFET analyzer."""

import argparse

from .jfet_model import drain_current, transfer_curve
from .plotting import plot_transfer_curve
from .self_bias import solve_self_bias


def _add_device_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    parser.add_argument("--vp", type=float, required=True, help="VP in V (must be negative)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="N-channel JFET DC analyzer (Lab 05)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    transfer = subparsers.add_parser("transfer", help="Evaluate ID at one VGS")
    _add_device_args(transfer)
    transfer.add_argument("--vgs", type=float, required=True, help="VGS in V")

    curve = subparsers.add_parser("curve", help="Generate transfer curve data and PNG")
    _add_device_args(curve)
    curve.add_argument("--points", type=int, default=201, help="number of VGS samples")
    curve.add_argument("--output", default="outputs/transfer_curve.png",
                       help="PNG output path")
    curve.add_argument("--vdd", type=float, default=None, help="optional VDD in V for Q-point")
    curve.add_argument("--rd", type=float, default=None, help="optional RD in kOhm for Q-point")
    curve.add_argument("--rs", type=float, default=None, help="optional RS in kOhm for Q-point")

    bias = subparsers.add_parser("bias", help="Solve the DC self-bias Q-point")
    bias.add_argument("--vdd", type=float, required=True, help="VDD in V")
    bias.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    bias.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    _add_device_args(bias)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "transfer":
        try:
            result = drain_current(args.idss, args.vp, args.vgs)
        except ValueError as exc:
            print(f"ERROR: {exc}")
            return 2
        if result["status"] == "out_of_range":
            print(result["message"])
            return 2
        print(f"VGS = {result['vgs_v']:.3f} V | ID = {result['id_ma']:.3f} mA | "
              f"status = {result['status']}")
        return 0

    if args.command == "bias":
        try:
            result = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
        except ValueError as exc:
            print(f"ERROR: {exc}")
            return 2
        print(f"IDQ = {result['idq_ma']:.3f} mA")
        print(f"VGSQ = {result['vgsq_v']:.3f} V")
        print(f"VD = {result['vd_v']:.3f} V")
        print(f"VS = {result['vs_v']:.3f} V")
        print(f"VDSQ = {result['vdsq_v']:.3f} V")
        print(f"status = {result['status']}")
        print(result["message"])
        return 0

    try:
        points = transfer_curve(args.idss, args.vp, args.points)
        q_point = None
        if args.vdd is not None and args.rd is not None and args.rs is not None:
            q_point = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 2

    print("VGS (V) | ID (mA) | status")
    for point in points:
        id_text = "cutoff" if point["id_ma"] is None else f"{point['id_ma']:.4f}"
        print(f"{point['vgs_v']:8.3f} | {id_text:>8} | {point['status']}")

    if q_point is not None:
        print(f"Q: ID={q_point['idq_ma']:.3f} mA, VGS={q_point['vgsq_v']:.3f} V")
        print(f"Q status = {q_point['status']}")
        print(q_point["message"])

    output = plot_transfer_curve(points, args.output, q_point=q_point)
    if output is None:
        print("PNG not written because matplotlib is unavailable")
    else:
        print(f"PNG: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
