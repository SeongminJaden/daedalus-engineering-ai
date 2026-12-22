"""Transfer fixed lateral choices to paired axial sections of WEB 400."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_roller_contact as prior

PARENT = "fb57dc8b92fffbb3c1e341fdd656c1a1fb9ad49d620cc2a0e5673106794b7a11"
STATIONS = [-190,-150,-100,-50,0,50,100,150,190]


def measure(name, x, a, b, owners_a, owners_b, side, offsets):
    # Use the same population for all five placements.
    shared = (side*x >= -1) & (side*x <= 8)
    if (not np.all(owners_a[shared] == name) or not np.all(owners_b[shared] == name)
            or not np.isfinite([a[shared], b[shared]]).all()):
        return dict(excluded=True, source_owners=sorted(set(owners_a[shared])),
                    export_owners=sorted(set(owners_b[shared])))
    result = []
    for delta in offsets:
        mask = abs(x-side*(4+delta)) <= 4
        result.append(float((b[mask].max()-a[mask].max())*1000))
    return dict(excluded=False, shifts_mm=result)


def study(directory):
    raw = (prior.ROOT / "workcell-roller-window-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed selection")
    parent = json.loads(raw)
    window, = [w for w in parent["cases"][-1]["windows"] if w["limit_mm"] == .1]
    selected, = window["longest"]
    offsets = [0., *selected]
    points = [(name, x, z+station/1000) for name,x,z in prior.sites()
              if name.startswith("roller-") and name != "roller-12" for station in STATIONS]
    samples = np.array([(x,z) for x in np.arange(-8,8.01,.015625) for z in (-1,0,1)])
    hashes = json.loads((prior.ROOT / "workcell-web-400.json").read_bytes())["geometry"]

    def scan(file, key):
        data = (directory / file).read_bytes()
        if sha256(data).hexdigest() != hashes[key]["sha256"]:
            raise ValueError("Changed workcell")
        return prior.sample(prior.load(data), points=points, offsets=samples/1000)

    a, oa = scan("workcell.glb", "source")
    b, ob = scan("workcell_glb.low.glb", "export")
    rows = []
    for i, (name, _, _) in enumerate(points):
        for side in (-1,1):
            rows.append(dict(roller=int(name[-2:]), axial_mm=STATIONS[i%len(STATIONS)],
                             center_mm=side*4, **measure(name, samples[:,0], a[i], b[i],
                                                        oa[i], ob[i], side, offsets)))
    return dict(schema="daedalus.roller_axial.v1", parent_sha256=PARENT, offsets_mm=offsets,
                pitch_mm=.015625, cases=rows, scope="WEB 400. Roller 12 excluded by parent ownership. "
                "Axial offsets relative to Z = -200 mm. Require exact paired ownership over the union "
                "of five placements on each side. Negative lateral offsets move inward. Sampled heights only.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
