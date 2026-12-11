"""Select upper-arm and forearm tube gauges from a finite candidate set."""
import argparse
from dataclasses import replace
from itertools import product
import json
import math

from .arm import starting_sections
from .payload import load_waypoints, screen
from .spec import SPEC


def _gauges(values, section):
    if not 1 <= len(values) <= 8:
        raise ValueError("Supply 1 to 8 candidate gauges per tube")
    if any(not math.isfinite(w) or not 0 < 2*w < min(section.outer_width_m, section.outer_height_m)
           for w in values):
        raise ValueError("Each gauge must be positive and leave a hollow section")
    return sorted(set(values))


def select_walls(upper_walls_m, forearm_walls_m, stress_limit_pa, tool_limit_m, limits_nm, *,
                 target_kg=SPEC.payload_kg, tool_mass_kg=0., tool_com_m=(0., 0., 0.), waypoints=None,
                 wall_undersize_m=(0., 0.)):
    """Compare catalog pairs at fixed outer dimensions, payload, tool and sampled poses."""
    if any(not math.isfinite(x) or x <= 0 for x in (stress_limit_pa, tool_limit_m)):
        raise ValueError("Supply positive finite allowable stress and displacement limits")
    sections = starting_sections()
    upper = _gauges(upper_walls_m, sections["upper_arm"])
    forearm = _gauges(forearm_walls_m, sections["forearm"])
    if len(wall_undersize_m) != 2 or any(not math.isfinite(w) or w < 0 for w in wall_undersize_m):
        raise ValueError("Supply finite nonnegative wall undersizes for upper arm and forearm")
    du, df = wall_undersize_m
    if du >= min(upper) or df >= min(forearm):
        raise ValueError("Wall undersize must leave positive thickness for every candidate")

    def evaluate(a, b):
        overrides = {"upper_arm": replace(sections["upper_arm"], wall_thickness_m=a),
                     "forearm": replace(sections["forearm"], wall_thickness_m=b)}
        sample = screen(limits_nm, target_kg=target_kg, tool_mass_kg=tool_mass_kg, tool_com_m=tool_com_m,
                        section_overrides=overrides, waypoints=waypoints)
        design = sample["candidate"]
        stresses = design["beam_peaks"]
        governing = max(stresses, key=lambda link: stresses[link]["root_normal_stress_pa"])
        stress = stresses[governing]["root_normal_stress_pa"]
        displacement = design["tool_bending"]["peak_m"]
        passed = stress <= stress_limit_pa and displacement <= tool_limit_m and design["target_within_static_limits"]
        row = dict(upper_wall_m=a, forearm_wall_m=b, arm_link_mass_kg=design["link_mass_kg"],
                   peak_root_stress_pa=stress, stress_link=governing,
                   stress_pose=stresses[governing]["root_normal_stress_pa_pose"],
                   peak_tool_bending_m=displacement, bending_pose=design["tool_bending"]["peak_pose"],
                   stress_passes=stress <= stress_limit_pa, bending_passes=displacement <= tool_limit_m,
                   torque_passes=design["target_within_static_limits"], passes=passed)
        return row, sample

    rows = []
    for a, b in product(upper, forearm):
        nominal, sample = evaluate(a, b)
        row = nominal.copy()
        if du or df:
            endpoints = {"nominal": nominal}
            if du:
                endpoints["upper_reduced"] = evaluate(a - du, b)[0]
            if df:
                endpoints["forearm_reduced"] = evaluate(a, b - df)[0]
            if du and df:
                endpoints["both_reduced"] = evaluate(a - du, b - df)[0]
            row["endpoints"] = endpoints
            row["failed_endpoints"] = [name for name, point in endpoints.items() if not point["passes"]]
            for flag in ("stress_passes", "bending_passes", "torque_passes"):
                row[flag] = all(point[flag] for point in endpoints.values())
            row["passes"] = not row["failed_endpoints"]
        rows.append(row)
    best = min((row for row in rows if row["passes"]), key=lambda row: row["arm_link_mass_kg"], default=None)
    return dict(selected=best, candidates=rows, allowable_root_stress_pa=stress_limit_pa,
                allowable_tool_bending_m=tool_limit_m, target_kg=target_kg, tool_mass_kg=tool_mass_kg,
                tool_com_m=list(tool_com_m), poses_rad=sample["poses_rad"], torque_margin=sample["margin"],
                torque_limits_nm=sample["limits_nm"], wall_undersize_m=list(wall_undersize_m))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upper-walls-m", nargs="+", type=float, required=True)
    parser.add_argument("--forearm-walls-m", nargs="+", type=float, required=True)
    parser.add_argument("--stress-limit-pa", type=float, required=True)
    parser.add_argument("--tool-limit-m", type=float, required=True)
    parser.add_argument("--limits-nm", type=float, nargs=6, required=True)
    parser.add_argument("--target-kg", type=float, default=SPEC.payload_kg)
    parser.add_argument("--tool-mass-kg", type=float, default=0.)
    parser.add_argument("--tool-com-m", nargs=3, type=float, default=(0., 0., 0.))
    parser.add_argument("--wall-undersize-m", nargs=2, type=float, default=(0., 0.),
                        metavar=("UPPER", "FOREARM"), help="Maximum thickness loss at fixed outer dimensions")
    parser.add_argument("--waypoints", help="JSON file mapping pose names to six joint angles in radians")
    args = parser.parse_args()
    try:
        if args.waypoints:
            args.waypoints = load_waypoints(args.waypoints)
        print(json.dumps(select_walls(**vars(args)), indent=2, allow_nan=False))
    except (OSError, ValueError, OverflowError) as exc:
        parser.error(str(exc))
