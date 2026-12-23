"""Assumed ±0.10 mm wall scenarios around the 3.5 mm timed-pose design.

Each scenario rebuilds geometry, mass, inertia and beam section. The tolerance band
is an authored design sensitivity only, not a measured manufacturing distribution or
qualification. Prescribed motion and 0/250 g TCP point loads remain fixed.
"""
import json
from . import embodiment_demo_pose_midwall as midwall
from . import embodiment_demo_pose_wall as wall

PARENT = "embodiment-demo-pose-midwall-v1.json"
SHA = "c4ab8573fec96a1f19a08a4760a63cf4df67969c6d375151284f488e0dc4f6a0"
NOMINAL_MM = 3.5
TOLERANCE_MM = 0.10
VARIANTS_MM = (3.4, 3.5, 3.6)
OBJECTIVES = ("shoulder_abs_nm", "peak_stress_pa", "tip_displacement_m")


def design(change_m, wall_mm):
    if wall_mm not in VARIANTS_MM:
        raise ValueError("Wall gauge is outside the registered tolerance scenarios")
    stock = wall.design(change_m, 4)
    return wall.section_arm(stock, (50, 70, wall_mm))


def run():
    parent = wall.payload.load(PARENT, SHA)
    source = wall.payload.load(wall.base.tracking.PARENT, wall.base.tracking.SHA)
    designs = []
    for route in source["cases"]:
        change = route["change_m"]
        schedule_sha = wall.demo._digest(route["records"])
        parent_cases = [c for c in parent["new_designs"] if c["change_m"] == change]
        if len(parent_cases) != 1 or parent_cases[0]["source_joint_records_sha256"] != schedule_sha:
            raise ValueError("Parent design or timed schedule mismatch")
        cases = []
        for gauge in VARIANTS_MM:
            arm = design(change, gauge)
            cases.append(dict(
                wall_mm=gauge,
                deviation_from_nominal_mm=round(gauge - NOMINAL_MM, 2),
                source_joint_records_sha256=schedule_sha,
                **wall.evaluate(arm, route, source["knots"]),
            ))
        for i, case in enumerate(cases):
            for mass in wall.MASSES:
                record = case["by_mass_kg"][str(mass)]
                values = [record["peaks"][key][key] for key in OBJECTIVES]
                dominated_by = []
                for other in cases:
                    candidate = other["by_mass_kg"][str(mass)]
                    other_values = [candidate["peaks"][key][key] for key in OBJECTIVES]
                    if all(a <= b for a, b in zip(other_values, values, strict=True)) and any(
                        a < b for a, b in zip(other_values, values, strict=True)
                    ):
                        dominated_by.append(other["wall_mm"])
                case.setdefault("comparison", {})[str(mass)] = {
                    "objective_values": values,
                    "dominated_by_mm": dominated_by,
                }
        designs.append(dict(change_m=change, source_joint_records_sha256=schedule_sha, cases=cases))
    return dict(
        schema="daedalus.demo_pose_wall_tolerance.v1",
        scope=__doc__,
        sources={PARENT: SHA, **parent["sources"]},
        nominal_wall_mm=NOMINAL_MM,
        assumed_absolute_tolerance_mm=TOLERANCE_MM,
        scenarios_wall_mm=list(VARIANTS_MM),
        tolerance_is_measured=False,
        demo_id=source["demo_id"],
        split=source["split"],
        knots_sha256=source["knots_sha256"],
        grid_points_per_interval=wall.N,
        density_kg_m3=wall.base.DENSITY,
        tcp_local_center_m=wall.payload.TCP,
        objectives_minimize=list(OBJECTIVES),
        designs=designs,
    )


if __name__ == "__main__":
    print(json.dumps(run(), sort_keys=True, indent=2, allow_nan=False))
