"""Screen nominal and ±0.10 mm fabricated-wall scenarios on a synthetic timed pose route.

Only archived sampled responses count. Missing gauge/load combinations remain unknown.
A witnessed exceedance also excludes the continuous interval; sampled passes alone
cannot establish the response between wall gauges. Limits are supplied by the caller.
"""
import argparse
import json
import math

from . import embodiment_pose_structural_filter as nominal

BASE = "embodiment-pose-structural-filter-v1.json"
BASE_SHA = "00bbabf5b58ae416d11f797edd2db9c8b07d56375f60523baaf42c86782f220c"
BAND = "embodiment-demo-pose-wall-tolerance-v1.json"
BAND_SHA = "8376b550610990726adfc877b66fc6e0aae9581cb24d8c6ea1ee64abf35ddc52"
FIELDS = {"peak_root_stress_pa": "peak_stress_pa", "peak_tip_deflection_m": "tip_displacement_m"}


def verdict(statuses):
    if "excluded" in statuses:
        return "excluded"
    return "passes_scenario" if all(s == "passes_scenario" for s in statuses) else "unassessed"


def screen(stress_limit_pa=None, deflection_limit_m=None):
    limits = dict(zip(FIELDS, (stress_limit_pa, deflection_limit_m), strict=True))
    for value in limits.values():
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
            raise ValueError("Limits must be finite and nonnegative")
    load = nominal.mid.wall.payload.load
    base, band = load(BASE, BASE_SHA), load(BAND, BAND_SHA)
    if (any(base[k] != band[k] for k in ("demo_id", "split", "knots_sha256"))
            or band["assumed_absolute_tolerance_mm"] != 0.1 or band["scenarios_wall_mm"] != [3.4, 3.5, 3.6]):
        raise ValueError("Incompatible task or wall assumptions")
    cases = []
    for design in base["cases"]:
        width = design["wall_mm"]
        route, = [r for r in band["designs"] if r["change_m"] == design["change_m"]]
        schedule = design["joint_records_sha256"]
        if route["source_joint_records_sha256"] != schedule:
            raise ValueError("Joint schedules differ")
        rows = []
        for stock in design["loads"]:
            mass = stock["payload_kg"]
            for gauge in (round(width - 0.1, 1), width, round(width + 0.1, 1)):
                demands = trace = geometry = None
                if gauge == width:
                    demands, trace, geometry = stock["demands"], stock["trace_sha256"], design["design_sha256"]
                for candidate in route["cases"]:
                    if candidate["wall_mm"] != gauge:
                        continue
                    if candidate["source_joint_records_sha256"] != schedule:
                        raise ValueError("Tolerance case uses a different schedule")
                    geometry = candidate["design_sha256"]
                    record = candidate["by_mass_kg"].get(str(mass))
                    if record:
                        values = {k: record["peaks"][f][f] for k, f in FIELDS.items()}
                        if gauge == width and (geometry != design["design_sha256"] or demands != values
                                               or trace != record["trace_sha256"]):
                            raise ValueError("Nominal control mismatch")
                        demands, trace = values, record["trace_sha256"]
                checks = {k: None if demands is None or cap is None else demands[k] <= cap
                          for k, cap in limits.items()}
                status = verdict(["unassessed" if v is None else "passes_scenario" if v else "excluded"
                                  for v in checks.values()])
                rows.append(dict(wall_mm=gauge, payload_kg=mass, design_sha256=geometry, trace_sha256=trace,
                                 demands=demands, checks=checks, status=status))
        available = [r for r in rows if r["demands"] is not None]
        worst = {k: max(available, key=lambda r: r["demands"][k]) for k in FIELDS}
        sampled = verdict([r["status"] for r in rows])
        cases.append(dict(change_m=design["change_m"], nominal_wall_mm=width, design_sha256=design["design_sha256"],
                          joint_records_sha256=schedule, rows=rows, worst_observed=worst,
                          nominal_status=verdict([r["status"] for r in rows if r["wall_mm"] == width]),
                          three_gauge_status=sampled, continuous_interval_status=(
                              "excluded" if sampled == "excluded" else "unassessed")))
    return dict(schema="daedalus.pose_tolerance_filter.v1", scope=__doc__, sources={BASE: BASE_SHA, BAND: BAND_SHA},
                demo_id=base["demo_id"], split=base["split"], knots_sha256=base["knots_sha256"],
                assumed_absolute_tolerance_mm=0.1, limits=limits, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress-limit-pa", type=float)
    parser.add_argument("--deflection-limit-m", type=float)
    args = parser.parse_args()
    print(json.dumps(screen(args.stress_limit_pa, args.deflection_limit_m), indent=2, sort_keys=True, allow_nan=False))
