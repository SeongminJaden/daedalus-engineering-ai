"""Find common stock gauges for named, discrete payload center-of-mass scenarios."""
import argparse
import json
import math

from .payload import load_waypoints
from .wall_sizing import displacement_point, add_static_arguments, select_walls


def compare_scenarios(scenarios, *, export_directory=None, **options):
    """Select one common geometry for a sequence of (name, tool-local XYZ) load cases."""
    if not 1 <= len(scenarios) <= 8:
        raise ValueError("Specify 1 to 8 named payload CoM scenarios")
    centers = {}
    for name, xyz in scenarios:
        if not isinstance(name, str) or not name.strip() or name in centers:
            raise ValueError("Supply unique nonempty scenario names")
        if (not isinstance(xyz, (tuple, list)) or len(xyz) != 3
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in xyz)):
            raise ValueError("Each payload CoM needs three finite coordinates in metres")
        centers[name] = list(xyz)

    candidates = {}
    for name, xyz in centers.items():
        report = select_walls(**options, payload_com_m=xyz)
        for row, summary in zip(report["candidates"], report["tradeoffs"], strict=True):
            gauges = (row["upper_wall_m"], row["forearm_wall_m"])
            item = candidates.setdefault(gauges, dict(upper_wall_m=gauges[0], forearm_wall_m=gauges[1],
                    arm_link_mass_kg=row["arm_link_mass_kg"], failed_scenarios={}, worst_displacement_m=None))
            if not row["passes"]:
                item["failed_scenarios"][name] = summary["findings"]
            point = displacement_point(row, report["target_kg"], report.get("required_reserve_kg", 0.))
            if item["worst_displacement_m"] is None or point["worst_displacement_m"] > item["worst_displacement_m"]:
                item.update(worst_displacement_m=point["worst_displacement_m"],
                            displacement_witness=dict(scenario=name, payload_com_m=xyz, **point["witness"]))
    objective = report["selection_objective"]
    common = [row for row in candidates.values() if not row["failed_scenarios"]]

    def rank(row):
        group = (row["arm_link_mass_kg"], row["upper_wall_m"], row["forearm_wall_m"])
        return (row["worst_displacement_m"], *group) if objective == "min-worst-displacement" else group

    selected = min(common, key=rank, default=None)
    scope = {k: v for k, v in report.items() if k not in (
        "selected", "candidates", "tradeoffs", "mass_displacement_frontier", "qualified_by_mass",
        "selection_result", "payload_com_m", "link_mass_budget")}
    if options.get("link_mass_budget_kg") is not None:
        scope["link_mass_budget_kg"] = options["link_mass_budget_kg"]
    result = dict(scenarios=centers, scope=scope, selected=selected, common_count=len(common),
                  candidates=list(candidates.values()))
    if export_directory is not None and selected is not None:
        from .wall_export import export_selected
        # Replay only the chosen gauges; each case must describe the same stock.
        gauges = dict(upper_walls_m=[selected["upper_wall_m"]], forearm_walls_m=[selected["forearm_wall_m"]])
        cases = {}
        for name, xyz in centers.items():
            replay = select_walls(**(options | gauges), payload_com_m=xyz)
            row = replay["selected"]
            if row is None:
                raise ValueError(f"Selected stock no longer qualifies in scenario {name!r}")
            reserve = row.get("reserve_case")
            nominal = {k:v for k,v in row.items() if k not in ("endpoints", "reserve_case", "selection_result")}
            target = row.get("endpoints", {"nominal": nominal})
            cases[name] = dict(payload_com_m=xyz, target_endpoints=target)
            if reserve is not None:
                cases[name]["reserve_endpoints"] = reserve.get("endpoints", {"nominal":reserve})
        stock = {k:selected[k] for k in ("upper_wall_m", "forearm_wall_m", "arm_link_mass_kg")}
        handoff = dict(**stock, passes=True, scenario_qualification=dict(scope=scope, cases=cases,
                       worst_displacement_m=selected["worst_displacement_m"],
                       displacement_witness=selected["displacement_witness"]))
        if objective == "min-worst-displacement":
            handoff["selection_result"] = dict(**stock, worst_displacement_m=selected["worst_displacement_m"],
                                               witness=selected["displacement_witness"])
        export_selected(handoff, export_directory)
        result["export_directory"] = str(export_directory)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    add_static_arguments(parser)
    parser.add_argument("--scenario", action="append", required=True, nargs=4, metavar=("NAME", "X", "Y", "Z"),
                        help="Named payload center in tool-local metres, repeat up to eight times")
    parser.add_argument("--export-selected", metavar="NEW_DIR",
                        help="Write STEP, URDF and qualification for the stock common to every scenario")
    args = parser.parse_args()
    try:
        if args.waypoints:
            args.waypoints = load_waypoints(args.waypoints)
        cases = [(name, [float(x), float(y), float(z)]) for name, x, y, z in vars(args).pop("scenario")]
        directory = vars(args).pop("export_selected")
        result = compare_scenarios(cases, export_directory=directory, **vars(args))
        print(json.dumps(result, indent=2, allow_nan=False))
        if directory is not None and result["selected"] is None:
            parser.exit(2, "No common qualifying design. No bundle written.\n")
    except (ValueError, OSError, OverflowError, ModuleNotFoundError) as exc:
        parser.error(str(exc))
