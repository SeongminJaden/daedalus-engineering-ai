"""Find one X correction for a rigid set of finite WEB 400 reference footprints."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_backup as backup

ROOT = backup.gap.fault.tilt.prior.ROOT
PARENT = "da5595b9a7382348826f8e6f602ef92d9db1d87f7c4c6a8cb2c693ab6bf6741e"


def shared(bounds, width):
    left = max(edge[0] for edge in bounds)
    right = min(edge[1] for edge in bounds)
    result = backup.placement.solve(left, right, 3.5, width)
    if abs(result["center_shift_mm"]) + 3.5 + width / 2 >= 1000 * backup.gap.LIMIT:
        raise ValueError("Outside verified window")
    return result


def study(directory):
    raw = (ROOT / "workcell-pin-stagger-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed staggered positions")
    sites = np.array(json.loads(raw)["sites_xz_m"])
    label = json.loads((ROOT / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    meshes = [backup.load(directory / file, label[key + "_sha256"])
              for file, key in (("workcell.glb", "source"), ("workcell_glb.low.glb", "export"))]
    rows = []
    for width in (2., 2.95, 3.):
        edges = [[backup.limits(asset, site, width) for asset in meshes] for site in sites]
        bounds = [(max(a[0], b[0]), min(a[1], b[1])) for a, b in edges]
        pairs = [shared(bounds[:i] + bounds[i+1:], width) for i in range(3)]
        rows.append(dict(edges_mm=edges, all_sites=shared(bounds, width), omit_one=pairs))
    return dict(schema="daedalus.pin_stagger_window.v1", parent_sha256=PARENT,
                sites_xz_m=sites.tolist(), cases=rows,
                scope="Source then WEB 400 export per site. Axis-aligned squares with independent "
                "XZ translations up to 3.5 mm. One X correction common to all retained sites and "
                "both assets. Pair corrections assume known omission before placement. Positive "
                "margin required. No camera rotation, blur or bias inference.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
