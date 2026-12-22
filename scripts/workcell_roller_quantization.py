"""Sensitivity of archived roller fits to a common depth quantizer origin."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_phase_bound as phase

PARENT = "87a00a2f97c0ed404a800f82fd7cdb22a1a61624ede5bff3601899582e4e0067"


def bins(y, step):
    if step <= 0 or not np.isfinite(step):
        raise ValueError("Invalid depth step")
    # Between half-bin crossings all depths change by the same additive
    # offset, absorbed by the free height in the translation fit.
    cuts = np.unique(np.r_[0., np.remainder(y + step/2, step), step])
    for a, b in zip(cuts[:-1], cuts[1:]):
        offset = (a+b)/2
        yield a, b, offset + step*np.floor((y-offset)/step + .5)


def sweep(old, hull, x, y, step):
    fractions = dict(fail=0., unresolved=0., passed=0.)
    rows = []
    for a, b, rounded in bins(y, step):
        lower = old["lower_mm"] - np.ptp(rounded-y)/2 - phase.GUARD
        if lower > .1:
            result = dict(decision="fail", lower_mm=float(lower))
        else:
            result = phase.bracket(hull, x, rounded, tolerance=.00001)
        label = result["decision"]
        fractions["passed" if label == "pass" else label] += float((b-a)/step)
        rows.append(dict(origin_interval_mm=[float(a), float(b)], **result))
    return dict(step_um=step*1000, origin_fraction=fractions, intervals=rows)


def study(directory):
    raw = (phase.prior.fit.prior.ROOT / "workcell-roller-phase-bound-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed phase bounds")
    rows = []
    for old, patch in zip(json.loads(raw)["cases"], phase.prior.fit.patches(directory), strict=True):
        ref, hull, _, x, y, _ = patch
        if old["roller"] != ref["roller"]:
            raise ValueError("Changed patch order")
        rows.append(dict(roller=ref["roller"], suffix_only=ref["suffix_only"],
                         sweeps=[sweep(old, hull, x, y, step) for step in (.001, .002, .005, .010, .020)]))
    return dict(schema="daedalus.roller_quantization.v1", parent_sha256=PARENT, cases=rows,
                scope="Synthetic nearest-bin rounding of archived WEB 400 target depths only. "
                "Same origin for every ray. Fractions measure origin lengths excluding ties. "
                "Source remains continuous in height. No sensor or service precision inferred.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
