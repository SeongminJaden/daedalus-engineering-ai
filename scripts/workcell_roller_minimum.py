"""Find minimum common column sets rejecting a rigid phase fit on WEB 400."""
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_columns as prior


PARENT = "1a51a4d6fac345bc3eded00869d0e02700d88ddd6f581beebd138a1e9b16b868"


def candidates(rows):
    # A passing fit remains feasible on every subset of its rays.
    required = {t["omitted_x_mm"] for row in rows if not row["suffix_only"]
                for t in row["trials"] if t["decision"] == "pass"}
    columns = {t["omitted_x_mm"] for t in rows[0]["trials"]}
    optional = sorted(columns - required)
    for n in range(len(optional)+1):
        for extra in combinations(optional, n):
            yield sorted(required.union(extra))


def minimum(trials):
    def exact(t):
        values = [row["decision"] for row in t["fits"] if not row["suffix_only"]]
        if not values:
            raise ValueError("No exact-name rollers")
        return values
    possible = [t for t in trials if "pass" not in exact(t)]
    if not possible:
        raise ValueError("No common rejection")
    size = min(len(t["x_mm"]) for t in possible)
    finalists = [t for t in possible if len(t["x_mm"]) == size]
    if any("unresolved" in exact(t) for t in finalists):
        raise ValueError("Minimum unresolved")
    return [t["x_mm"] for t in finalists]


def study(directory):
    root = prior.phase.prior.fit.prior.ROOT
    raw = (root / "workcell-roller-columns-v1.json").read_bytes()
    full = (root / "workcell-roller-phase-bound-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT or sha256(full).hexdigest() != prior.PARENT:
        raise ValueError("Changed column or phase archive")
    rows = json.loads(raw)["cases"]
    patches = list(prior.phase.prior.fit.patches(directory))
    trials = []
    for columns in candidates(rows):
        fits = []
        for row, base, patch in zip(rows, json.loads(full)["cases"], patches, strict=True):
            ref, hull, _, x, y, _ = patch
            if not ref["roller"] == row["roller"] == base["roller"]:
                raise ValueError("Changed roller order")
            omitted = set(x) - set(columns)
            if not omitted:
                bound = base
            elif len(omitted) == 1:
                bound = next(t for t in row["trials"] if t["omitted_x_mm"] in omitted)
            else:
                keep = np.isin(x, columns)
                bound = prior.phase.bracket(hull, x[keep], y[keep], tolerance=.0005)
                if bound["decision"] == "unresolved":
                    bound = prior.phase.bracket(hull, x[keep], y[keep], tolerance=.00001)
            fits.append(dict(roller=row["roller"], suffix_only=row["suffix_only"],
                             lower_mm=bound["lower_mm"], upper_mm=bound["upper_mm"],
                             decision=bound["decision"], angle_deg=bound["angle_deg"],
                             dx_mm=bound["dx_mm"], dy_mm=bound["dy_mm"]))
        trials.append(dict(x_mm=columns, fits=fits))
    return dict(schema="daedalus.roller_minimum.v1", parent_sha256=PARENT,
                minimum_sets_mm=minimum(trials), trials=trials,
                scope="WEB 400 native depths. Minimize whole columns with all three Z offsets. "
                "Require rejection on each exact-name roller. Suffix control excluded from selection.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
