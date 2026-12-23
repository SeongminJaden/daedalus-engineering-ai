"""Filter sampled dynamic shoulder torque, beam root stress, and tip deflection.

The three peaks are independent maxima on the same synthetic development schedule.
Limits are caller inputs. A pass covers the three modeled payloads and sampled
poses only. No motor, material qualification or continuous-time bound is inferred.
"""
import argparse
import json
import math

from . import embodiment_pose_tolerance_filter as prior

SCHEDULE = "embodiment-demo-pose-schedule-v1.json"
SCHEDULE_SHA = "383b8bba5b582a3873c3178e8384198a7fbdd71dbbc3b033ebd517c4b04caff0"
nominal = prior.nominal
SOURCES = {prior.BASE: prior.BASE_SHA, nominal.SOURCE: nominal.SHA,
           nominal.mid.PARENT: nominal.mid.SHA, SCHEDULE: SCHEDULE_SHA}
TORQUE = "peak_abs_shoulder_torque_nm"


def screen(stress_limit_pa=None, deflection_limit_m=None, dynamic_torque_limit_nm=None):
    limits = dict(peak_root_stress_pa=stress_limit_pa, peak_tip_deflection_m=deflection_limit_m)
    limits[TORQUE] = dynamic_torque_limit_nm
    if any(v is not None and (type(v) not in (int, float) or not math.isfinite(v) or v < 0)
           for v in limits.values()):
        raise ValueError("Expected finite nonnegative scenario limits")
    structure, mid, endpoints, schedule = [nominal.mid.wall.payload.load(k, v) for k, v in SOURCES.items()]
    if any(len({s[k] for s in (structure, mid, endpoints, schedule)}) != 1 for k in ("demo_id", "split", "knots_sha256")):
        raise ValueError("Task identity mismatch")
    if mid["minimize"] != endpoints["minimize"] or mid["grid_points_per_interval"] != endpoints["grid_points_per_interval"]:
        raise ValueError("Objective or sampling convention differs")
    cases = []
    for design in structure["cases"]:
        route, = [r for r in schedule["cases"] if r["change_m"] == design["change_m"]]
        if nominal.mid.wall.demo._digest(route["records"]) != design["joint_records_sha256"]:
            raise ValueError("Joint schedule mismatch")
        rows = []
        for entry in design["loads"]:
            mass = entry["payload_kg"]
            if mass == mid["payload_kg"]:
                candidates = mid["cases"]
            else:
                group, = [g for g in endpoints["groups"] if g["payload_kg"] == mass]
                candidates = group["candidates"]
            record, = [r for r in candidates if r["design_sha256"] == design["design_sha256"]]
            trace = record["samples_sha256"] if mass == mid["payload_kg"] else record["structural_load_trace_sha256"]
            if (trace != entry["trace_sha256"] or record["source_joint_records_sha256"] != design["joint_records_sha256"]
                    or any(record[k] != design[k] for k in ("wall_mm", "change_m"))):
                raise ValueError("Unmatched design, schedule or payload trace")
            values = dict(zip(mid["minimize"], record["objective_values"], strict=True))
            if any(values[k] != v for k, v in entry["demands"].items()):
                raise ValueError("Structural demands differ from paired torque record")
            demands = {k: values[k] for k in limits}
            checks = {k: None if v is None or demands[k] is None else demands[k] <= v for k, v in limits.items()}
            status = "excluded" if False in checks.values() else "unassessed" if None in checks.values() else "passes_scenario"
            rows.append(dict(payload_kg=mass, demands=demands, checks=checks, status=status,
                             structural_trace_sha256=trace,
                             shoulder_trace_sha256=record.get("shoulder_samples_sha256", trace)))
        cases.append(dict(change_m=design["change_m"], wall_mm=design["wall_mm"], design_sha256=design["design_sha256"],
                          joint_records_sha256=design["joint_records_sha256"], loads=rows,
                          status=prior.verdict([r["status"] for r in rows])))
    return dict(schema="daedalus.pose_dynamic_filter.v1", scope=__doc__, sources=SOURCES, demo_id=schedule["demo_id"],
                split=schedule["split"], knots_sha256=schedule["knots_sha256"], initial_seed_rad=schedule["initial_seed_rad"],
                grid_points_per_interval=mid["grid_points_per_interval"], limits=limits, cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress-limit-pa", type=float)
    parser.add_argument("--deflection-limit-m", type=float)
    parser.add_argument("--dynamic-torque-limit-nm", type=float)
    args = parser.parse_args()
    print(json.dumps(screen(args.stress_limit_pa, args.deflection_limit_m, args.dynamic_torque_limit_nm),
                     indent=2, sort_keys=True, allow_nan=False))
