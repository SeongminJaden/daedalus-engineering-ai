"""Peak center-share errors for the eight possible source/WEB states of each triplet."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.validate_roller_restoration import profile_tables


def measure(data):
    study, angles, local = profile_tables(data, tuple(range(24)))
    result = {k: study[k] for k in ("job", "travel_mm", "stiffness_ratios", "source_sha256", "decoded_sha256")}
    result["step_deg"] = float(angles[2]-angles[0])
    for key, start in (("grid", 0), ("midpoints", 1)):
        costs = []
        for window, table in local.items():
            row = []
            for restored in product((0, 1), repeat=3):
                web = tuple(i for i, flag in zip(window, restored, strict=True) if not flag)
                row.append(float(np.abs(table[web]-table[()])[start::2].max()))
            costs.append(row)
        result[key] = costs
    return result


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
