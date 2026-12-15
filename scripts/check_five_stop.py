"""Full-scene validation of the 20-exposure, five-stop job 400 candidate."""
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_relocated_occlusion import compare_views
from scripts.check_relocated_route import clearance,optimize_routes


def study(root,data):
    keys = ("sixth-schedule","relocated-route","dropout-travel","recovery-routes",
            "diagonal","magnitudes","yaw-readings")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    schedule,previous,motion,archive,control,poses,yaw = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(schedule["inputs"][k]!=hashes[k] for k in keys[4:]) or
            any(previous["inputs"][k]!=hashes[k] for k in keys[2:5])):
        raise ValueError("Changed motion or measurement inputs")
    counts = schedule["separate"]["counts"]
    if (counts!=schedule["pooled"]["counts"] or counts[-1]!=4 or sum(counts)!=20 or
            yaw["standoff_um"]!=930):
        raise ValueError("Changed inspection plan")
    routes = optimize_routes(schedule["stops"],counts,previous["routes"],motion)
    report = clearance(root,hashes,routes,motion,control,archive,5)
    expected = {f:{n:[ranks] for n,ranks in parts.items()}
                for f,parts in schedule["rank_floors_um"].items()}
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    view, = compare_views(root,[(schedule["stops"][-1],expected)],pattern,poses,control,yaw)
    report["new_view"] = view
    return report


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
