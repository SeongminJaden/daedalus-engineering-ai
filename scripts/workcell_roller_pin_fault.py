"""Measure the effect of a missing or biased roller pin on depth decisions."""
from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_datum as prior

PARENT = "0e73a8d522657b0d42251fa6a1b70d19bebe7a248c34a42be99d08540cb2af03"
LIMIT = .1


def flip_distance(errors, gain):
    # A scalar pin bias b passes every ray iff lo <= b <= hi.
    lo = (errors.max(axis=1) - LIMIT) / gain
    hi = (errors.min(axis=1) + LIMIT) / gain
    return np.where(lo > hi, np.inf, np.where(lo > 0, lo, np.where(hi < 0, -hi, np.minimum(-lo, hi))))


def study():
    raw = (prior.camera.ROOT / "workcell-roller-datum-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed datum archive")
    observations = list(prior.observations())
    rows = []
    for pin in (0, 1):
        for paired in (True, False):
            gain = .5 if paired else 1.
            trials = []
            for angle, wrong, delta, truth in observations:
                datum = delta[:, 1:].mean(axis=1) if paired else delta[:, pin+1]
                errors = delta[:, 0] - datum
                if not np.array_equal(abs(errors).max(axis=1) > LIMIT, truth):
                    raise ValueError("Unexpected zero-bias classification")
                distances = flip_distance(errors, gain)
                for i in range(len(truth)):
                    trials.append((float(distances[i]), angle, wrong, i, bool(truth[i]), errors[i]))
            first = min(trials, key=lambda t: t[0])
            results = []
            for bias in (-.2, -.05, -.02, 0., .02, .05, .2):
                misses = alarms = 0
                for _, _, _, _, bad, error in trials:
                    flag = bool(abs(error - bias * gain).max() > LIMIT)
                    misses += bad and not flag
                    alarms += flag and not bad
                results.append(dict(bias_mm=bias, misses=misses, false_alarms=alarms))
            rows.append(dict(biased_pin=pin, other_present=paired, comparisons=len(trials),
                             flip_distance_mm=first[0], witness=dict(degrees=first[1],
                             wrong_pivot=first[2], roller=first[3], misaligned=first[4]), cases=results))
    return dict(schema="daedalus.roller_pin_fault.v1", parent_sha256=PARENT, limit_mm=LIMIT,
                rows=rows, scope="One constant signed depth error across nine rays of the indicated pin. "
                "Other pin either clean or unavailable. Strict two-pin policy abstains on every missing "
                "pair. Distance is the infimum absolute bias changing a decision, with equality accepted "
                "at the depth limit. Synthetic camera model only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
