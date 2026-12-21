"""Compare the single reference and two-of-three gate near the WEB 400 yaw transition."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_yaw_area as area

PARENT = "c2f9b5959ab14bdfef3228e496c5dd2a11e02e1fd2591aa899f7075178ab7598"


def evaluate(meshes, centers, corners, shift):
    bounds = [area.yaw.assess(meshes, c, corners)["bound_mm"] for c in centers[1:]]
    if min(bounds) <= 0:
        raise ValueError("Secondary reference needs direct sampling")
    samples = area.measure(meshes, centers[0], corners, shift)
    for s in samples:
        # The two remaining footprints are entirely on the planar deck.
        votes = [abs(s["mean_mm"]) <= 1., True, True]
        s["single"] = votes[0]
        s["majority"] = sum(votes) >= 2
        s["omit_one"] = [sum(votes) - v >= 2 for v in votes]
    return dict(other_bounds_mm=bounds, samples=samples)


def study(directory):
    raw = (area.ROOT / "workcell-pin-yaw-area-v1.json").read_bytes()
    placement = (area.ROOT / "workcell-pin-stagger-window-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT or sha256(placement).hexdigest() != area.yaw.PARENT:
        raise ValueError("Changed yaw controls")
    sites = np.array(json.loads(placement)["sites_xz_m"])
    label = json.loads((area.ROOT / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    meshes = {k: area.yaw.prior.backup.load(directory / file, label[k + "_sha256"])
              for k, file in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"))}
    rows = []
    for sign in (-1, 1):
        shifts = {tuple(r["shift_mm"]) for r in json.loads(raw)["cases"] if r["degrees"] * sign > 0}
        shift, = shifts
        for step in range(26, 40):
            degrees = sign * step / 100
            centers, corners = area.yaw.transform(sites, degrees)
            cases = {k: evaluate(m, centers, corners, shift) for k, m in meshes.items()}
            rows.append(dict(degrees=degrees, shift_mm=shift, **cases))
    return dict(schema="daedalus.pin_yaw_vote.v1", parent_sha256=PARENT, cases=rows,
                scope="Mean height relative to each planar deck, inclusive 1 mm gate. "
                "Unbiased corner fit assumed. Two passing sites required even after omission "
                "of one site in index order. Discrete angles and midpoint estimates only.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
