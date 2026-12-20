"""Select minimum-mass sampled walls under tracking, displacement and stiffness-margin limits."""
import argparse
from itertools import product
import json
import math

from . import embodiment_wall_profile_evidence as grid

FILE = "embodiment-wall-profile-evidence-v7.json"
SHA = "9cb228cef17ccbf265c58bdb0439e4fd382f08fe5d666321b575d87601ff84b2"


def checkpoint():
    return grid.ref.frozen(FILE, SHA)


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def assess_walls(evidence, limits, walls):
    """Assess required station, model and phase coordinates for the supplied walls."""
    coordinates = set(product(grid.STATIONS, walls, grid.ASSIGNMENTS, grid.PHASES))
    indexed = {}
    for row in evidence["records"]:
        key = tuple(row[k] for k in grid.KEYS)
        if key not in coordinates or key in indexed:
            raise ValueError("Unexpected or duplicate evidence coordinate")
        indexed[key] = row
    candidates = []
    for wall in walls:
        problems, unknown, observed = [], [], []
        for key in sorted(k for k in coordinates if k[1] == wall):
            coord = dict(zip(grid.KEYS, key))
            row = indexed.get(key)
            if not row or row.get("status") not in ("pass", "fail"):
                unknown.append(dict(trial=coord, reason="missing_or_unknown_trial"))
                continue
            if not row.get("source_sha256") or evidence["sources"].get(row.get("source_file")) != row["source_sha256"]:
                unknown.append(dict(trial=coord, reason="missing_or_inconsistent_provenance"))
                continue
            if row["status"] == "fail" or row.get("failure_reasons"):
                problems.append(dict(trial=coord, reason="archived_failure", details=row.get("failure_reasons")))
            m = row.get("metrics") or {}
            if not all(finite(m.get(k)) for k in ("forearm_mass_kg", "effective_margin_nm_rad",
                                                   "peak_displacement_m", "transfer_rms_m")) or min(
                    m["forearm_mass_kg"], m["peak_displacement_m"], m["transfer_rms_m"]) < 0:
                unknown.append(dict(trial=coord, reason="invalid_metrics"))
                continue
            observed.append((coord, dict(effective_margin_nm_rad=m["effective_margin_nm_rad"],
                                         peak_displacement_um=m["peak_displacement_m"] * 1e6,
                                         transfer_rms_mm=m["transfer_rms_m"] * 1e3), m["forearm_mass_kg"]))
        masses = {m for _, _, m in observed}
        mass = next(iter(masses)) if len(masses) == 1 else None
        if len(masses) > 1:
            unknown.append(dict(reason="inconsistent_wall_mass"))
        constraints = {}
        for metric, limit in limits.items():
            lower = metric == "effective_margin_nm_rad"
            value = (min if lower else max)((v[metric] for _, v, _ in observed), default=None)
            margin = None if value is None else (value - limit if lower else limit - value)
            witnesses = [c for c, v, _ in observed if v[metric] == value]
            constraints[metric] = dict(limit=limit, worst_observed=value, signed_margin=margin, witnesses=witnesses)
            if margin is not None and margin < 0:
                problems.append(dict(reason="query_limit", metric=metric, witnesses=witnesses))
        status = "infeasible" if problems else "unknown" if unknown else "feasible"
        candidates.append(dict(wall_mm=wall, forearm_mass_kg=mass, status=status,
                               constraints=constraints, failures=problems, unknowns=unknown))
    return candidates


def select(evidence, *, min_stiffness_margin_nm_rad=36500., max_displacement_um=1., max_tracking_rms_mm=8.42):
    """Compare the eight required development conditions for each discrete physical wall."""
    limits = {"effective_margin_nm_rad": min_stiffness_margin_nm_rad,
              "peak_displacement_um": max_displacement_um, "transfer_rms_mm": max_tracking_rms_mm}
    if not all(finite(x) and x >= 0 for x in limits.values()):
        raise ValueError("Limits must be finite and nonnegative")
    if evidence["schema"] != "daedalus.wall_profile_evidence.v7" or evidence["split"] != "development":
        raise ValueError("Expected development v7 evidence")
    candidates = assess_walls(evidence, limits, grid.WALLS)
    feasible = [r for r in candidates if r["status"] == "feasible"]
    best = min((r["forearm_mass_kg"] for r in feasible), default=None)
    winners = [r["wall_mm"] for r in feasible if r["forearm_mass_kg"] == best]
    unresolved = any(r["status"] == "unknown" and (
        best is None or r["forearm_mass_kg"] is None or r["forearm_mass_kg"] <= best) for r in candidates)
    return dict(schema="daedalus.wall_profile_selector.v1", split=evidence["split"], limits=limits,
                fixed_support=evidence["limits"], status="unknown" if unresolved else "selected" if winners else "infeasible",
                selected_wall_mm=[] if unresolved else winners, lightest_verified_wall_mm=winners, candidates=candidates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--min-stiffness-margin-nm-rad", type=float, default=36500.)
    parser.add_argument("--max-displacement-um", type=float, default=1.)
    parser.add_argument("--max-tracking-rms-mm", type=float, default=8.42)
    args = parser.parse_args()
    try:
        report = select(checkpoint(), **vars(args))
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(dict(report, source_file=FILE, source_sha256=SHA), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
