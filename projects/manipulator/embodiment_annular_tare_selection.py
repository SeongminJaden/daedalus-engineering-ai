"""Select the coarsest observed tare resolution covering a stationary bias interval."""
import argparse
from decimal import Decimal, InvalidOperation
import json

from . import embodiment_annular_tare_dataset as dataset

SOURCE = ("embodiment-annular-tare-dataset-v1.json",
          "6cabe4185e85ea41c9cb5bfc5400ab67742410702fda781d09de9d5d3d4d48fa")
BUILDS = ("high_preload", "low_preload")


def intersects(cell, lower, upper, lower_closed, upper_closed):
    a, b = map(Decimal, cell["bounds_nm"])
    if cell["kind"] == "point":
        return ((lower < a or lower == a and lower_closed)
                and (a < upper or a == upper and upper_closed))
    return lower < b and upper > a


def select(lower_nm, upper_nm, builds=BUILDS, *, lower_closed=True, upper_closed=True, root=dataset.w.io.ROOT):
    try:
        lower, upper = (Decimal(str(v)) for v in (lower_nm, upper_nm))
    except InvalidOperation as error:
        raise ValueError("Use finite decimal bias bounds in N·m") from error
    if (not lower.is_finite() or not upper.is_finite() or lower > upper
            or lower < -dataset.sensor.BOUND or upper > dataset.sensor.BOUND):
        raise ValueError("Interval must be inside the archived stationary bias domain")
    if type(lower_closed) is not bool or type(upper_closed) is not bool:
        raise ValueError("Endpoint inclusion must be boolean")
    if lower == upper and not (lower_closed and upper_closed):
        raise ValueError("Empty bias interval")
    builds = tuple(builds)
    if not builds or len(set(builds)) != len(builds) or set(builds) - set(BUILDS):
        raise ValueError("Request one or both registered spring builds")
    panel = dataset.w.io.read(root, *SOURCE)
    cells = [row for row in panel["pairs"] if row["build"] in builds
             and intersects(row, lower, upper, lower_closed, upper_closed)]
    if {row["build"] for row in cells} != set(builds):
        raise ValueError("Missing requested build coverage")
    options = {}
    for idx, step in enumerate(panel["step_order_nm"]):
        observed = sorted({row["episode_ids"][idx] for row in cells})
        failed = [key for key in observed if panel["episodes"][key]["passed"] is False]
        unknown = [key for key in observed if panel["episodes"][key]["passed"] is not True and key not in failed]
        witnesses = [dict(build=row["build"], kind=row["kind"], cell_bounds_nm=row["bounds_nm"],
                          episode_id=row["episode_ids"][idx]) for row in cells if row["episode_ids"][idx] in failed]
        options[step] = dict(feasible=not failed and not unknown, episode_ids=observed, failed_ids=failed,
                             unknown_ids=unknown, failed_cells=witnesses)
    eligible = [step for step, option in options.items() if option["feasible"]]
    return dict(schema="daedalus.annular-tare-selection.v1", source=dict([SOURCE]), builds=sorted(builds),
                interval_nm=[str(lower), str(upper)], lower_closed=lower_closed, upper_closed=upper_closed,
                cell_count_by_build={name: sum(row["build"] == name for row in cells) for name in sorted(builds)},
                selected_step_nm=max(eligible, key=Decimal, default=None), options=options,
                scope=panel["evaluation_group"], split=panel["split"], start_sha256=panel["start_sha256"])


def demo():
    return {name: select(lower, upper, **kwargs) for name, lower, upper, kwargs in (
        ("full_domain_both_builds", "-.020", ".020", {}),
        ("full_domain_high_build", "-.020", ".020", {"builds": ("high_preload",)}),
        ("before_positive_tie", "0", ".0025", {"upper_closed": False}),
        ("including_positive_tie", "0", ".0025", {}))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--interval", nargs=2, metavar=("LOWER", "UPPER"), help="Bias bounds in N·m")
    parser.add_argument("--build", choices=BUILDS, action="append")
    parser.add_argument("--open-lower", action="store_true")
    parser.add_argument("--open-upper", action="store_true")
    args = parser.parse_args()
    if args.interval:
        try:
            result = select(*args.interval, builds=args.build or BUILDS, lower_closed=not args.open_lower,
                            upper_closed=not args.open_upper)
        except ValueError as error:
            parser.error(str(error))
    elif args.build or args.open_lower or args.open_upper:
        parser.error("Provide --interval with build or endpoint options")
    else:
        result = demo()
    print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
