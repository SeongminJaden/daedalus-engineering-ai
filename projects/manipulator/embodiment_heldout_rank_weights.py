"""Preference sensitivity using exact, normalized dense ranks on nine frozen designs."""
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement
import json
import math

from . import embodiment_heldout_common_sites as common

SOURCE = ("embodiment-heldout-common-sites-v1.json",
          "e8b763582232c42fdc1b93a3da2e45a1847b8a61c60ef8934fd3e9a4a2dc493d")
OBJECTIVES = (*common.pareto.MINIMIZE, *common.pareto.MAXIMIZE)


def normalized_ranks(rows):
    ranks = {key: [] for key in rows}
    for i, name in enumerate(OBJECTIVES):
        values = [row[i] for row in rows.values()]
        if not all(math.isfinite(x) for x in values):
            raise ValueError("Incomplete objective")
        ordered = sorted(set(values), reverse=name in common.pareto.MAXIMIZE)
        for key, row in rows.items():
            ranks[key].append(Fraction(ordered.index(row[i]), max(1, len(ordered)-1)))
    return ranks


def sensitivity(rows, denominator=8):
    ranks = normalized_ranks(rows)
    outcomes = Counter()
    witnesses = {}
    for cuts in combinations_with_replacement(range(denominator+1), len(OBJECTIVES)-1):
        edges = (0, *cuts, denominator)
        weights = tuple(b-a for a,b in zip(edges, edges[1:]))
        scores = {k:sum(w*r for w,r in zip(weights, v)) for k,v in ranks.items()}
        best = min(scores.values())
        tied = tuple(sorted(k for k,s in scores.items() if s == best))
        outcomes[tied] += 1
        witnesses.setdefault(tied, weights)
    # Every linear score is a convex combination of its scores at pure weights.
    robust = sorted(k for k,v in ranks.items() if all(x == 0 for x in v))
    return dict(normalized_ranks={k:[str(x) for x in v] for k,v in ranks.items()},
                weight_denominator=denominator, grid_points=sum(outcomes.values()),
                winners_on_entire_closed_simplex=robust,
                grid_winner_sets=[dict(designs=list(keys), count=count, example_weight_numerators=witnesses[keys])
                                  for keys,count in sorted(outcomes.items())])


def study():
    cad = common.cad
    pareto = cad.load(*cad.PARETO)
    shared = cad.load(*SOURCE)
    if shared["pareto_sha256"] != cad.PARETO[1]:
        raise ValueError("Mismatched Pareto ancestry")
    cases = {name:{c["design_sha256"]:c for c in p["cases"]} for name,p in shared["policies"].items()}
    scopes = {}
    designs = {}
    for scope in ("all_accepted_peaks", "common_peaks"):
        rows = {}
        for c in pareto["candidates"]:
            key = c["design_sha256"]
            peak = [max(p[key][scope][metric] for p in cases.values()) for metric in common.METRICS]
            if scope == "all_accepted_peaks" and peak != [c[k] for k in OBJECTIVES[1:3]]:
                raise ValueError("Unmatched structural peaks")
            rows[key] = [c["forearm_mass_kg"], *peak, c["teacher_sites_passed"], c["clone_sites_passed"]]
            designs[key] = dict(length_m=c["length_m"], wall_mm=c["wall_mm"])
        scopes[scope] = sensitivity(rows)
    return dict(schema="daedalus.heldout_rank_weights.v1", pareto_sha256=cad.PARETO[1],
                common_sites_sha256=SOURCE[1], split=pareto["split"], trajectory_group_id=pareto["trajectory_group_id"],
                objectives=OBJECTIVES, designs=designs, scopes=scopes, default_selection=None,
                interpretation="Dense ranks span zero (best) to one (worst) within each objective. "
                "Equal values share rank; a constant objective is zero. Minimize the weighted sum. "
                "Static peaks take the larger response across policies within each site scope. "
                "Full-path site pass counts are retained in both scopes. Grid counts are descriptive, "
                "not probabilities. Reused synthetic held-out evidence; no acceptability thresholds.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
