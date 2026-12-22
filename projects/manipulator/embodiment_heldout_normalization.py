"""Compare three dimensionless preference score conventions on the same finite roster."""
from collections import Counter
from decimal import Decimal, localcontext
from fractions import Fraction
from itertools import combinations_with_replacement, combinations
import json

from . import embodiment_heldout_rank_weights as prior

SOURCE = ("embodiment-heldout-rank-weights-v1.json",
          "d5315f2cff611c5fb846aba0a7adc1c4eb88d7a743e06ca7b5187375cbfe4f95")


def scales(rows):
    ranks = prior.normalized_ranks(rows)
    linear = {k:[] for k in rows}
    standard = {k:[] for k in rows}
    for i, objective in enumerate(prior.OBJECTIVES):
        sign = -1 if objective in prior.common.pareto.MAXIMIZE else 1
        values = {k:Decimal(str(r[i]))*sign for k,r in rows.items()}
        low, high = min(values.values()), max(values.values())
        mean = sum(values.values()) / len(values)
        sd = (sum((x-mean)**2 for x in values.values()) / len(values)).sqrt()
        for k,x in values.items():
            linear[k].append(Fraction(x-low)/Fraction(high-low) if high != low else 0)
            standard[k].append((x-mean)/sd if sd else Decimal(0))
    return dict(dense=ranks, minmax=linear, standard=standard)


def sweep(rows, precision):
    with localcontext() as ctx:
        ctx.prec = precision
        scales_by_name = scales(rows)
        grid = {}
        for cuts in combinations_with_replacement(range(9), 4):
            bounds = (0, *cuts, 8)
            w = tuple(b-a for a,b in zip(bounds, bounds[1:]))
            grid[w] = {}
            for name, values in scales_by_name.items():
                scores = {k:sum(n*x for n,x in zip(w,v)) for k,v in values.items()}
                best = min(scores.values())
                # Decimal sqrt is rounded. Preserve ties within the arithmetic guard.
                guard = Decimal(10)**(10-precision) if name == "standard" else 0
                grid[w][name] = tuple(sorted(k for k,x in scores.items() if x-best <= guard))
        return grid


def study():
    cad = prior.common.cad
    ref = cad.load(*SOURCE)
    shared = cad.load(*prior.SOURCE)
    pareto = cad.load(*cad.PARETO)
    if ref["common_sites_sha256"] != prior.SOURCE[1] or ref["pareto_sha256"] != cad.PARETO[1]:
        raise ValueError("Normalization sources disagree")
    records = {p:{r["design_sha256"]:r for r in report["cases"]} for p,report in shared["policies"].items()}
    scopes = {}
    for scope, original in ref["scopes"].items():
        rows = {}
        for c in pareto["candidates"]:
            k = c["design_sha256"]
            peaks = [max(p[k][scope][m] for p in records.values()) for m in prior.common.METRICS]
            rows[k] = [c["forearm_mass_kg"], *peaks, c["teacher_sites_passed"], c["clone_sites_passed"]]
        grid = sweep(rows, 60)
        if grid != sweep(rows, 90):
            raise ValueError("Standard score winner sets change with arithmetic precision")
        histogram = {}
        for name in ("dense", "minmax", "standard"):
            counts = Counter(point[name] for point in grid.values())
            histogram[name] = [dict(designs=list(keys), count=count) for keys,count in sorted(counts.items())]
        if histogram["dense"] != [{k:r[k] for k in ("designs", "count")} for r in original["grid_winner_sets"]]:
            raise ValueError("Dense rank control differs from archive")
        changes = {}
        for a,b in combinations(histogram, 2):
            changed = [w for w,p in grid.items() if p[a] != p[b]]
            w = changed[0] if changed else None
            changes[a+"_vs_"+b] = dict(changed_winner_sets=len(changed), disjoint_winner_sets=sum(
                set(p[a]).isdisjoint(p[b]) for p in grid.values()),
                first_difference=dict(weight_numerators=w, winners=grid[w]) if w is not None else None)
        scopes[scope] = dict(grid_size=len(grid), histograms=histogram, comparisons=changes)
    return dict(schema="daedalus.heldout_normalization.v1", rank_archive_sha256=SOURCE[1],
                pareto_sha256=cad.PARETO[1], common_sites_sha256=prior.SOURCE[1], split=ref["split"],
                trajectory_group_id=ref["trajectory_group_id"], objectives=prior.OBJECTIVES,
                weight_denominator=8, scopes=scopes, default_selection=None,
                method="All nine designs define each scale. Orient each objective to minimize. Min-max uses exact "
                       "rational differences of archive decimals. Standard scores use population mean and standard "
                       "deviation, zero for constant columns; bounds apply only on this finite roster. "
                       "60/90-digit Decimal arithmetic checks all winners with 1e-50/1e-80 sum-score tie guards. "
                       "Counts refer only to the fixed preference grid on exploratory reused static evidence.")


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
