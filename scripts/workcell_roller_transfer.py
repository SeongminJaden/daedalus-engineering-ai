"""Transfer frozen five-column sets to remaining WEB 400 rollers."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.spatial import ConvexHull

from scripts import workcell_roller_minimum as selection
from scripts import workcell_roller_phase_bound as phase
from scripts.workcell_label_transfer import ROOT, sample, sites
from scripts.workcell_reuse import load

PARENT = "ed40cd8a1142d6e24c519e4c43ea44e089dcf69854f0838f0a4fcf28a425bae8"


def fit(hull, x, y, columns):
    mask = np.isin(x, columns)
    result = phase.bracket(hull, x[mask], y[mask], tolerance=.005)
    if result["decision"] == "unresolved":
        result = phase.bracket(hull, x[mask], y[mask], tolerance=.00005)
    profile = phase.prior.rotated(hull, result["angle_deg"])
    errors = y - np.interp(x-result["dx_mm"], *profile.T) - result["dy_mm"]
    return dict(columns_mm=columns, full_witness_peak_mm=float(max(abs(errors))), **result)


def study(directory):
    raw = (ROOT / "workcell-roller-minimum-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed selection")
    parent = json.loads(raw)
    sets = selection.minimum(parent["trials"])
    excluded = {r["roller"] for r in parent["trials"][0]["fits"]}
    points = [p for p in sites() if p[0].startswith("roller-") and int(p[0][-2:]) not in excluded]
    columns = [-8,-4,-1,0,1,4,8]
    x = np.repeat(columns, 3)
    offsets = np.column_stack((x, np.tile([-1,0,1], 7)))/1000
    hashes = json.loads((ROOT / "workcell-web-400.json").read_bytes())["geometry"]

    def scan(file, key):
        data = (directory / file).read_bytes()
        if sha256(data).hexdigest() != hashes[key]["sha256"]:
            raise ValueError("Changed scene")
        scene = load(data)
        return scene, *sample(scene, points=points, offsets=offsets)

    scene, source, original = scan("workcell.glb", "source")
    _, target, observed = scan("workcell_glb.low.glb", "export")
    rows = []
    for i, (name, origin, _) in enumerate(points):
        row = dict(roller=int(name[-2:]), owners=sorted(set(observed[i])))
        rows.append(row)
        if not np.all(original[i] == name) or not np.isfinite(source[i]).all():
            raise ValueError("Unexpected source")
        if not np.all(observed[i] == name) or not np.isfinite(target[i]).all():
            row["excluded"] = "Missing or changed owner"
            continue
        xy = scene.geometry[name].vertices[:, :2]
        hull = xy[ConvexHull(xy).vertices]*1000 - [origin*1000, 780.]
        np.testing.assert_allclose(np.interp(x, *phase.prior.rotated(hull, 0).T),
                                   source[i]*1000-780, rtol=0, atol=1e-8)
        y = target[i]*1000-780
        row["full"] = fit(hull, x, y, columns)
        row["reduced"] = [fit(hull, x, y, s) for s in sets]
        if any(r["lower_mm"] > row["full"]["upper_mm"] for r in row["reduced"]):
            raise ValueError("Contradictory subset bound")
    return dict(schema="daedalus.roller_transfer.v1", parent_sha256=PARENT, cases=rows,
                scope="Static WEB 400. Same scene, previously unused rollers for column selection. "
                "Require all 21 exact owners. Compare three frozen subsets with full refits.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
