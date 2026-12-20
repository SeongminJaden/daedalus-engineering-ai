"""Select minimum nominal forearm mass across sampled manufacturing tolerance scenarios."""
import argparse
from fractions import Fraction
import json

from . import embodiment_wall_profile_selector as single
from . import embodiment_wall_profile_supplement as extra

DEFAULT_SCENARIOS = tuple((wall, .02) for wall in single.grid.WALLS)


def mm(value):
    # Compute endpoints from the declared decimal dimensions before looking up evidence.
    try:
        return Fraction(str(value))
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("Wall dimensions must be finite numbers in mm") from exc


def worst_constraints(samples, limits):
    result = {}
    for metric, limit in limits.items():
        observed = [sample["constraints"][metric] for sample in samples if sample["constraints"]
                    and sample["constraints"][metric]["signed_margin"] is not None]
        extremum = min if metric == "effective_margin_nm_rad" else max
        value = extremum((row["worst_observed"] for row in observed), default=None)
        worst = [row for row in observed if row["worst_observed"] == value]
        margin = worst[0]["signed_margin"] if worst else None
        result[metric] = dict(limit=limit, worst_observed=value,
                              signed_margin=margin, witnesses=[w for row in worst for w in row["witnesses"]])
    return result


def select(evidence, scenarios=DEFAULT_SCENARIOS, *, supplement=None, **limits):
    """Compare paired nominal and symmetric ± tolerance values on the frozen development grid."""
    base = single.select(evidence, **limits)
    rows = {mm(row["wall_mm"]): row for row in base["candidates"]}
    if supplement is not None:
        record = extra.verified_record(evidence, supplement)
        supplemental_evidence = dict(records=[record], sources={extra.PRIMARY: extra.PRIMARY_SHA})
        row, = single.assess_walls(supplemental_evidence, base["limits"], (extra.WALL,))
        rows[mm(extra.WALL)] = row
    candidates = []
    seen = set()
    for nominal_raw, tolerance_raw in scenarios:
        nominal, tolerance = mm(nominal_raw), mm(tolerance_raw)
        if nominal <= tolerance or tolerance < 0:
            raise ValueError("Tolerance must be nonnegative and the lower wall must be positive")
        if (nominal, tolerance) in seen:
            raise ValueError("Duplicate nominal wall and tolerance scenario")
        seen.add((nominal, tolerance))
        roles = {}
        for name, wall in (("lower", nominal-tolerance), ("nominal", nominal), ("upper", nominal+tolerance)):
            roles.setdefault(wall, []).append(name)
        samples = []
        for wall, names in roles.items():
            row = rows.get(wall)
            sample = dict(wall_mm=float(wall), roles=names)
            if row is None:
                sample.update(status="unknown", constraints={}, failures=[], unknowns=[dict(reason="unsupported_wall")])
            else:
                sample.update((field, row[field]) for field in ("status", "constraints", "failures", "unknowns"))
            samples.append(sample)
        statuses = {s["status"] for s in samples}
        status = "infeasible" if "infeasible" in statuses else "unknown" if "unknown" in statuses else "feasible"
        candidates.append(dict(nominal_wall_mm=float(nominal), tolerance_mm=float(tolerance),
                               nominal_forearm_mass_kg=rows.get(nominal, {}).get("forearm_mass_kg"),
                               status=status, samples=samples, constraints=worst_constraints(samples, base["limits"])))
    if not candidates:
        raise ValueError("At least one manufacturing scenario is required")
    best = min((r["nominal_forearm_mass_kg"] for r in candidates if r["status"] == "feasible"), default=None)
    winners = [{k:r[k] for k in ("nominal_wall_mm", "tolerance_mm")} for r in candidates
               if r["status"] == "feasible" and r["nominal_forearm_mass_kg"] == best]
    unresolved = any(r["status"] == "unknown" and (
        best is None or r["nominal_forearm_mass_kg"] is None or r["nominal_forearm_mass_kg"] <= best)
                     for r in candidates)
    report = dict(schema="daedalus.wall_profile_tolerance.v1", split=base["split"],
                scope="Nominal and endpoint samples only. Interior manufacturing values are unassessed.",
                fixed_support=base["fixed_support"], limits=base["limits"],
                status="unknown" if unresolved else "selected" if winners else "infeasible",
                selected_scenarios=[] if unresolved else winners, lightest_verified_scenarios=winners,
                candidates=candidates)
    if supplement is not None:
        report["supplement"] = dict(file=extra.PRIMARY, sha256=extra.PRIMARY_SHA,
                                    trial={k:record[k] for k in single.grid.KEYS}, status=record["status"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", action="append", nargs=2, type=float, metavar=("NOMINAL_MM", "TOLERANCE_MM"))
    parser.add_argument("--min-stiffness-margin-nm-rad", type=float, default=36500.)
    parser.add_argument("--max-displacement-um", type=float, default=1.)
    parser.add_argument("--max-tracking-rms-mm", type=float, default=8.42)
    parser.add_argument("--with-supplement", action="store_true", help="Include the verified station 01 5.92 mm trial")
    args = vars(parser.parse_args())
    scenarios = args.pop("scenario") or DEFAULT_SCENARIOS
    try:
        supplement = extra.checkpoint() if args.pop("with_supplement") else None
        result = select(single.checkpoint(), scenarios, supplement=supplement, **args)
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(dict(result, source_file=single.FILE, source_sha256=single.SHA), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
