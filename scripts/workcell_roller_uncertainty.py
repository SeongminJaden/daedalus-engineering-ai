"""Bound the nine-ray depth gate over unknown pin offsets in the offline workcell."""
from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_pin_fault as fault

PARENT = "2c410d6f45300d0f06d4e679e204de30684a6555c6b36f1222efdf6605105ccf"
ROOT = fault.prior.camera.ROOT


def classify(errors, radius, guard=1e-9):
    """One unknown additive datum bias shared by the nine rays of a roller."""
    if not np.isfinite(guard) or guard < 0 or radius < 0 or not np.isfinite(radius) or not np.isfinite(errors).all():
        raise ValueError("Expected finite residuals and nonnegative bias radius")
    low = errors.max(axis=1) - fault.LIMIT
    high = errors.min(axis=1) + fault.LIMIT
    always_pass = (low <= -radius - guard) & (high >= radius + guard)
    always_flag = (low > high + 2*guard) | (low > radius + guard) | (high < -radius - guard)
    return np.where(always_pass, "pass", np.where(always_flag, "flag", "abstain"))


def study():
    raw = (ROOT / "workcell-roller-pin-fault-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed pin fault study")
    observations = list(fault.prior.observations())
    rows = []
    for mode in ("one_biased", "both_bounded", "pin0_only", "pin1_only"):
        for bound in (0., .01, .02, .05, .1):
            radius = bound / 2 if mode == "one_biased" else bound
            clear = flagged = 0
            uncertain = []
            for angle, wrong, delta, truth in observations:
                if mode in ("pin0_only", "pin1_only"):
                    errors = delta[:, 0] - delta[:, 1 if mode == "pin0_only" else 2]
                else:
                    errors = fault.prior.residuals(delta)[1]
                outcome = classify(errors, radius)
                if np.any((outcome == "pass") & truth) or np.any((outcome == "flag") & ~truth):
                    raise ValueError("Certain decision conflicts with axis labels")
                clear += int(sum(outcome == "pass"))
                flagged += int(sum(outcome == "flag"))
                ids = np.flatnonzero(outcome == "abstain").tolist()
                if ids:
                    uncertain.append(dict(degrees=angle, wrong_pivot=wrong, rollers=ids))
            rows.append(dict(mode=mode, pin_bound_mm=bound, datum_radius_mm=radius,
                             passed=clear, flagged=flagged, abstained=sum(len(u["rollers"]) for u in uncertain),
                             uncertain=uncertain))
    return dict(schema="daedalus.roller_uncertainty.v1", parent_sha256=PARENT, cases=rows,
                scope="Each pin has one unknown constant error over its nine rays. If one of two "
                "pins is exact the mean radius halves. Two bounded errors can align. Abstain if "
                "any admissible offset changes the inclusive 0.1 mm depth decision, with a 1e-9 mm roundoff guard. Axis labels "
                "checked only on the 96 nominal synthetic comparisons. No roller depth noise.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
