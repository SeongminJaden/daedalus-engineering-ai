"""Test constant vertical offsets on archived WEB 400 roller and pin patches."""
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_label_transfer import ROOT

PARENT = "f9bcc7b45c701b603302c465b80f734c7391cacfb2b087026d13cec159ab14b2"
LIMIT_MM = .1


def fit(values):
    v = np.asarray(values, dtype=float)
    if v.shape != (9,) or not np.isfinite(v).all():
        raise ValueError("Expected nine finite depth changes")
    low, high = int(v.argmin()), int(v.argmax())
    shift = (v[low] + v[high]) / 2
    radius = (v[high] - v[low]) / 2
    interval = [v[high] - LIMIT_MM, v[low] + LIMIT_MM] if radius <= LIMIT_MM else None
    grid = v.reshape(3, 3)
    return dict(shift_mm=float(shift), residual_mm=float(radius), extrema=[low, high],
                feasible_shift_mm=interval, x_span_mm=float(np.ptp(grid, axis=0).max()),
                z_span_mm=float(np.ptp(grid, axis=1).max()))


def study():
    raw = (ROOT / "workcell-roller-deck-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed depth archive")
    rows = []
    for row in json.loads(raw)["cases"]:
        roller, pin = map(np.array, (row["roller_mm"], row["pin_mm"]))
        rows.append(dict(roller=row["roller"], suffix_only=row["suffix_only"],
                         body=fit(roller), pin=fit(pin), differential=fit(roller-pin)))
    return dict(schema="daedalus.roller_shift.v1", parent_sha256=PARENT, limit_mm=LIMIT_MM,
                cases=rows, scope="Static paired WEB 400 depths. One unrestricted vertical shift "
                "per nine-ray vector. Half-range is the minimum attainable maximum residual. "
                "Intervals use the inclusive 0.1 mm gate. Span along one axis holds the other fixed. "
                "A fit does not identify rigid motion or establish alignment.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
