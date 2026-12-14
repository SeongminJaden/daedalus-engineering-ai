"""Find angle-setting triples that hide a separation in the wide reversal."""
from itertools import product
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_drift import fit


def first_match(series,depth,budget,drift,jitter):
    """Search from the outside inward so the first witness minimizes max error."""
    n = len(series)
    for step in range(depth+1):
        for a,b,c in product(range(step+1),repeat=3):
            if max(a,b,c)!=step:
                continue
            indices = [a,n-1-b,c]
            x,y,z = series[indices]
            if max(abs(x),abs(y),abs(z))>budget:
                continue
            # The linear term cancels at the average of the two A readings.
            if abs(x-2*y+z)>4*jitter:
                continue
            result = fit([x,y,z],[-1,0,1],budget,drift)
            if result["jitter_ppm"]<=jitter:
                return dict(depth_mdeg=step,indices=indices,**result)
    return None


def study(data):
    results = []
    for sample in ("holdout","confirm"):
        r = json.loads((data/f"workcell-web-400-reversal-{sample}.json").read_text())
        losses = []
        count = 0
        for row in r["rows"]:
            if not row["full"]["separated"]:
                continue
            count += 1
            series = np.asarray(row["outer_ppm"])
            witness = first_match(series,8,500.,30.,r["threshold_ppm"])
            if witness:
                losses.append(dict(phase_deg=row["phase_deg"],**witness))
        results.append(dict(sample=sample,full_separated=count,losses=losses,
                       guaranteed=[count-sum(x["depth_mdeg"]<=depth for x in losses) for depth in range(9)]))
    return results


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
