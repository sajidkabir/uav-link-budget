"""Command line interface: uav-link-budget."""

import argparse
import dataclasses
import json
import sys

from . import budget, presets
from .bands import eirp_cap_dbm, list_bands
from .link import LinkSpec, compute_link

PROG = "uav-link-budget"


def _spec_args(parser):
    parser.add_argument("--preset", default=None,
                        help="start from a named preset (see presets)")
    parser.add_argument("--spec", default=None,
                        help="JSON file with link values (see examples)")
    parser.add_argument("--freq-mhz", type=float, default=None)
    parser.add_argument("--tx-power-dbm", type=float, default=None)
    parser.add_argument("--tx-gain-dbi", type=float, default=None)
    parser.add_argument("--rx-gain-dbi", type=float, default=None)
    parser.add_argument("--sensitivity-dbm", type=float, default=None)
    parser.add_argument("--bandwidth-hz", type=float, default=None)
    parser.add_argument("--required-margin-db", type=float, default=None)
    parser.add_argument("--tx-loss-db", type=float, default=0.0)
    parser.add_argument("--rx-loss-db", type=float, default=0.0)
    parser.add_argument("--extra-loss-db", type=float, default=0.0)
    parser.add_argument("--noise-figure-db", type=float, default=0.0)


def _build_spec(args):
    base = presets.preset(args.preset) if args.preset else None
    file_values = {}
    if args.spec:
        with open(args.spec, encoding="utf-8") as handle:
            file_values = json.load(handle)
        unknown = set(file_values) - set(LinkSpec.__dataclass_fields__)
        if unknown:
            raise ValueError(
                "unknown fields in spec file: " + ", ".join(sorted(unknown)))
    values = {}
    for field in ("freq_mhz", "tx_power_dbm", "tx_gain_dbi",
                  "rx_gain_dbi", "sensitivity_dbm", "bandwidth_hz",
                  "required_margin_db", "tx_loss_db", "rx_loss_db",
                  "extra_loss_db", "noise_figure_db"):
        given = getattr(args, field, None)
        if given is not None:
            values[field] = given
        elif field in file_values:
            values[field] = file_values[field]
        elif base is not None:
            values[field] = getattr(base, field)
    missing = [f for f in ("freq_mhz", "tx_power_dbm", "tx_gain_dbi",
                           "rx_gain_dbi", "sensitivity_dbm")
               if f not in values]
    if missing:
        raise ValueError(
            "missing required link values: " + ", ".join(missing)
            + " (give them directly or with --preset)")
    return LinkSpec(**values)


def _print_budget(spec, result, distance_m):
    print(f"Link budget at {distance_m:g} m, {spec.freq_mhz:g} MHz")
    if spec.description:
        print(f"Preset: {spec.description}")
    print(f"  EIRP:              {result.eirp_dbm:8.2f} dBm")
    print(f"  Free-space loss:   {result.fspl_db:8.2f} dB")
    print(f"  Received power:    {result.received_dbm:8.2f} dBm")
    print(f"  Noise floor:       {result.noise_floor_dbm:8.2f} dBm")
    print(f"  SNR:               {result.snr_db:8.2f} dB")
    print(f"  Sensitivity:       {spec.sensitivity_dbm:8.2f} dBm")
    print(f"  Link margin:       {result.margin_db:8.2f} dB "
          f"(required {spec.required_margin_db:g} dB)")
    print(f"  Shannon capacity:  {result.shannon_mbps:8.2f} Mbit/s")
    print(f"  Fresnel radius:    {result.fresnel_radius_m:8.2f} m "
          f"(midpoint, keep 60% clear)")
    print(f"  Max range:         {result.max_range_m:8.0f} m "
          f"at {spec.required_margin_db:g} dB margin")
    if result.radio_horizon_km is not None:
        print(f"  Radio horizon:     {result.radio_horizon_km:8.2f} km")
    print("  Link closes" if result.closes else "  Link DOES NOT close")


def _as_json(obj):
    print(json.dumps(obj, indent=2))


def cmd_budget(args):
    spec = _build_spec(args)
    result = compute_link(spec, args.distance_m,
                          args.tx_height_m, args.rx_height_m)
    if args.format == "json":
        data = dataclasses.asdict(result)
        data["freq_mhz"] = spec.freq_mhz
        data["sensitivity_dbm"] = spec.sensitivity_dbm
        data["required_margin_db"] = spec.required_margin_db
        _as_json(data)
    else:
        _print_budget(spec, result, args.distance_m)
    return 0 if result.closes else 1


def cmd_range(args):
    spec = _build_spec(args)
    max_range = budget.max_range_m(
        spec.tx_power_dbm, spec.tx_gain_dbi, spec.rx_gain_dbi,
        spec.freq_mhz * 1e6, spec.sensitivity_dbm,
        spec.required_margin_db, spec.tx_loss_db, spec.rx_loss_db,
        spec.extra_loss_db)
    if args.format == "json":
        _as_json({"max_range_m": max_range,
                  "required_margin_db": spec.required_margin_db})
    else:
        print(f"Max range: {max_range:.0f} m "
              f"({max_range / 1000:.2f} km) "
              f"at {spec.required_margin_db:g} dB margin")
        if max_range == 0:
            print("The budget does not close at any distance: "
                  "raise power or gain, or lower the required margin.")
    return 0 if max_range > 0 else 1


def cmd_fresnel(args):
    radius = budget.fresnel_radius_m(args.distance_m,
                                     args.freq_mhz * 1e6, args.d1_m)
    point = "midpoint" if args.d1_m is None else f"{args.d1_m:g} m along"
    print(f"First Fresnel radius at {point}: {radius:.2f} m")
    print(f"Keep {0.6 * radius:.2f} m clear (60% rule).")
    if args.clearance_m is not None:
        ok = budget.fresnel_clearance_ok(args.clearance_m, radius)
        print(f"Clearance {args.clearance_m:g} m is "
              f"{args.clearance_m / radius * 100:.0f}% of the zone: "
              + ("clear" if ok else "NOT clear"))
        return 0 if ok else 1
    return 0


def cmd_horizon(args):
    horizon = budget.radio_horizon_km(args.tx_height_m, args.rx_height_m)
    print(f"Radio horizon: {horizon:.2f} km")
    return 0


def cmd_capacity(args):
    capacity = budget.shannon_capacity_bps(args.bandwidth_hz, args.snr_db)
    print(f"Shannon capacity: {capacity / 1e6:.2f} Mbit/s "
          f"({args.bandwidth_hz / 1e6:g} MHz, SNR {args.snr_db:g} dB)")
    return 0


def cmd_bands(args):
    rows = list_bands(args.region)
    print(f"{'Band':<16}{'Region':<8}{'Max EIRP':<10}Rule")
    for row in rows:
        print(f"{row.name:<16}{row.region:<8}{row.max_eirp_dbm:<10g}"
              f"{row.rule}")
        print(f"{'':<16}{row.note}")
    return 0


def cmd_presets(args):
    for name in presets.list_presets():
        spec = presets.preset(name)
        print(f"{name}: {spec.description}")
        print(f"  {spec.freq_mhz:g} MHz, TX {spec.tx_power_dbm:g} dBm, "
              f"TX gain {spec.tx_gain_dbi:g} dBi, RX gain "
              f"{spec.rx_gain_dbi:g} dBi, sensitivity "
              f"{spec.sensitivity_dbm:g} dBm, "
              f"{spec.bandwidth_hz / 1e3:g} kHz")
    return 0


def cmd_eirp(args):
    cap = eirp_cap_dbm(args.freq_mhz, args.region)
    eirp = budget.eirp_dbm(args.tx_power_dbm, args.tx_gain_dbi,
                           args.tx_loss_db)
    print(f"EIRP: {eirp:.2f} dBm, cap in {args.region.upper()} near "
          f"{args.freq_mhz:g} MHz: {cap:.1f} dBm")
    if eirp > cap:
        print(f"Over the cap by {eirp - cap:.2f} dB. Lower the power "
              "or the antenna gain.")
        return 1
    print("Within the cap.")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog=PROG,
        description="UAV command and control link budgets: Friis, "
        "margin, range, Fresnel zone, radio horizon, Shannon capacity.")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("budget", help="full budget at one distance")
    _spec_args(p)
    p.add_argument("--distance-m", type=float, required=True)
    p.add_argument("--tx-height-m", type=float, default=None)
    p.add_argument("--rx-height-m", type=float, default=None)
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.set_defaults(func=cmd_budget)

    p = sub.add_parser("range", help="maximum range at required margin")
    _spec_args(p)
    p.add_argument("--format", choices=["text", "json"], default="text")
    p.set_defaults(func=cmd_range)

    p = sub.add_parser("fresnel", help="first Fresnel zone radius")
    p.add_argument("--freq-mhz", type=float, required=True)
    p.add_argument("--distance-m", type=float, required=True)
    p.add_argument("--d1-m", type=float, default=None,
                   help="distance from transmitter to the point")
    p.add_argument("--clearance-m", type=float, default=None,
                   help="actual clearance to test against the 60% rule")
    p.set_defaults(func=cmd_fresnel)

    p = sub.add_parser("horizon", help="radio horizon for two heights")
    p.add_argument("--tx-height-m", type=float, required=True)
    p.add_argument("--rx-height-m", type=float, required=True)
    p.set_defaults(func=cmd_horizon)

    p = sub.add_parser("capacity", help="Shannon capacity for a channel")
    p.add_argument("--bandwidth-hz", type=float, required=True)
    p.add_argument("--snr-db", type=float, required=True)
    p.set_defaults(func=cmd_capacity)

    p = sub.add_parser("bands", help="licence-exempt bands and EIRP caps")
    p.add_argument("--region", default=None, help="EU or US")
    p.set_defaults(func=cmd_bands)

    p = sub.add_parser("presets", help="list the starting-point presets")
    p.set_defaults(func=cmd_presets)

    p = sub.add_parser("eirp", help="check EIRP against the regional cap")
    p.add_argument("--freq-mhz", type=float, required=True)
    p.add_argument("--region", required=True, help="EU or US")
    p.add_argument("--tx-power-dbm", type=float, required=True)
    p.add_argument("--tx-gain-dbi", type=float, required=True)
    p.add_argument("--tx-loss-db", type=float, default=0.0)
    p.set_defaults(func=cmd_eirp)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except (ValueError, OSError) as exc:
        print(f"{PROG}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
