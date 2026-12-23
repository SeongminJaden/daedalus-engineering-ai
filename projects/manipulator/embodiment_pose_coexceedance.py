"""Synchronous modeled shoulder-torque, root-stress and tip-deflection exceedances.

Only the 125 g archive retains all three coordinates at each grid index. Counts
use strict greater-than and count each archived interval endpoint occurrence, even
when two intervals share a time. Counts are discrete samples rather than durations.
The caller supplies scenario limits; missing limits leave dependent counts unknown.
"""
import argparse
import itertools
import json
import math

from . import embodiment_pose_dynamic_filter as parent

PARENT = "embodiment-pose-dynamic-filter-v1.json"
SHA = "2a64a72d421f93218c39d5572be6820e7360bb47536ff38b63d853fd1078d0a4"
MID = parent.nominal.SOURCE
MID_SHA = parent.nominal.SHA
FIELDS = ("shoulder_torque_nm", "peak_stress_pa", "tip_displacement_m")
GROUPS = [g for n in (1, 2, 3) for g in itertools.combinations(FIELDS, n)]


def summarize(rows, limits):
    by_group = {}
    for fields in GROUPS:
        key = "+".join(fields)
        if any(limits[f] is None for f in fields):
            by_group[key] = None
            continue
        indices = [[r["interval"], r["grid_index"]] for r in rows
                   if all(abs(r[f]) > limits[f] for f in fields)]
        by_group[key] = dict(count=len(indices), indices=indices)
    return by_group


def screen(torque_limit_nm=None, stress_limit_pa=None, deflection_limit_m=None):
    limits = dict(zip(FIELDS, (torque_limit_nm, stress_limit_pa, deflection_limit_m), strict=True))
    if any(v is not None and (type(v) not in (int, float) or not math.isfinite(v) or v < 0)
           for v in limits.values()):
        raise ValueError("Expected finite nonnegative limits")
    load = parent.nominal.mid.wall.payload.load
    prior = load(PARENT, SHA)
    src = load(MID, MID_SHA)
    if any(src[k] != prior[k] for k in ("knots_sha256", "demo_id", "split", "grid_points_per_interval")):
        raise ValueError("Task identity mismatch")
    cases = []
    clocks = {}
    digest = parent.nominal.mid.wall.demo._digest
    for design in prior["cases"]:
        record, = [c for c in src["cases"] if c["design_sha256"] == design["design_sha256"]]
        entry, = [r for r in design["loads"] if r["payload_kg"] == src["payload_kg"] == .125]
        rows = record["samples"]
        trace = digest(rows)
        if (trace != entry["structural_trace_sha256"] or trace != entry["shoulder_trace_sha256"]
                or trace != record["samples_sha256"] or record["source_joint_records_sha256"] != design["joint_records_sha256"]
                or any(record[k] != design[k] for k in ("change_m", "wall_mm"))):
            raise ValueError("Mismatched structural or torque trace")
        clock = [(r["interval"], r["grid_index"], r["time_s"]) for r in rows]
        if [(i, j) for i, j, _ in clock] != [(i, j) for i in range(3) for j in range(65)]:
            raise ValueError("Incomplete 195-sample clock")
        clocks[design["design_sha256"]] = clock
        cases.append(dict(change_m=design["change_m"], wall_mm=design["wall_mm"], design_sha256=design["design_sha256"],
                          joint_records_sha256=design["joint_records_sha256"], samples_sha256=trace,
                          clock_sha256=digest(clock), payload_kg=.125, sample_count=len(rows),
                          exceedances=summarize(rows, limits)))
    pairs = []
    for wall in (3, 3.5, 4):
        short, nominal = sorted((c for c in cases if c["wall_mm"] == wall), key=lambda c:c["change_m"])
        if clocks[short["design_sha256"]] != clocks[nominal["design_sha256"]]:
            raise ValueError("Cannot pair different sample times")
        counts = {}
        for key, s in short["exceedances"].items():
            n = nominal["exceedances"][key]
            counts[key] = None if s is None else dict(short_minus_nominal=s["count"]-n["count"],
                both_designs_same_index=len(set(map(tuple,s["indices"])) & set(map(tuple,n["indices"]))))
        pairs.append(dict(wall_mm=wall, short_design_sha256=short["design_sha256"],
                          nominal_design_sha256=nominal["design_sha256"], counts=counts))
    return dict(schema="daedalus.pose_coexceedance.v1", scope=__doc__, sources={PARENT:SHA, MID:MID_SHA},
                limits=limits, demo_id=src["demo_id"], split=src["split"], knots_sha256=src["knots_sha256"],
                initial_seed_rad=prior["initial_seed_rad"], cases=cases, pairs=pairs,
                unassessed_payloads_kg=[0.,.25], unassessed_reason="Only peak beam witnesses archived for these payloads.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--torque-limit-nm", type=float)
    cli.add_argument("--stress-limit-pa", type=float)
    cli.add_argument("--deflection-limit-m", type=float)
    args = cli.parse_args()
    print(json.dumps(screen(args.torque_limit_nm, args.stress_limit_pa, args.deflection_limit_m),
                     sort_keys=True, indent=2, allow_nan=False))
