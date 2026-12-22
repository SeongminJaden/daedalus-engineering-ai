"""Leave out one lateral column at a time from archived WEB 400 depth patches."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_phase_bound as phase

PARENT = "87a00a2f97c0ed404a800f82fd7cdb22a1a61624ede5bff3601899582e4e0067"


def omissions(hull, x, y, full):
    columns, counts = np.unique(x, return_counts=True)
    if len(columns) != 7 or not np.all(counts == 3) or len(y) != len(x):
        raise ValueError("Expected seven three-ray columns")
    for column in columns:
        keep = x != column
        result = phase.bracket(hull, x[keep], y[keep], tolerance=.0005)
        if result["decision"] == "unresolved":
            result = phase.bracket(hull, x[keep], y[keep], tolerance=.00001)
        if result["lower_mm"] > full["upper_mm"]:
            raise ValueError("Subset contradicts full fit")
        profile = phase.prior.rotated(hull, result["angle_deg"])
        errors = y - np.interp(x-result["dx_mm"], *profile.T) - result["dy_mm"]
        if abs(max(abs(errors[keep])) + phase.GUARD - result["upper_mm"]) > 1e-9:
            raise ValueError("Witness mismatch")
        yield dict(omitted_x_mm=float(column), held_peak_mm=float(max(abs(errors[~keep]))), **result)


def study(directory):
    raw = (phase.prior.fit.prior.ROOT / "workcell-roller-phase-bound-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed phase bounds")
    rows = []
    for old, patch in zip(json.loads(raw)["cases"], phase.prior.fit.patches(directory), strict=True):
        ref, hull, _, x, y, _ = patch
        if old["roller"] != ref["roller"] or old["decision"] != "fail":
            raise ValueError("Unexpected full-patch control")
        rows.append(dict(roller=ref["roller"], suffix_only=ref["suffix_only"],
                         trials=list(omissions(hull, x, y, old))))
    return dict(schema="daedalus.roller_columns.v1", parent_sha256=PARENT, cases=rows,
                scope="Archived WEB 400. Refit 18 native depth rays at each omission, then "
                "score the missing three without adjustment. Decisions refer to retained rays.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
