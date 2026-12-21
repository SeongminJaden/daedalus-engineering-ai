"""Rigid yaw of staggered WEB 400 reference footprints with bounded translation."""
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np

from scripts import workcell_pin_stagger_window as prior

PARENT = "772f2481d08be28f5ede8ba9289f5eb325c61bf51e1d73006cdab54ba88f1a78"
SIGNS = np.array(list(product((-1., 1.), repeat=2)))
gap = prior.backup.gap


def transform(sites, degrees):
    angle = np.deg2rad(degrees)
    c, s = np.cos(angle), np.sin(angle)
    rotation = np.array([[c, -s], [s, c]])
    centers = sites[1] + (sites - sites[1]) @ rotation.T
    corners = .001 * SIGNS @ rotation.T
    return centers, corners


def assess(meshes, center, corners):
    parts, rollers, _ = gap.local_window(meshes, center)
    half = .0035 + abs(corners).max()
    if half >= gap.LIMIT:
        raise ValueError("Reference exceeds checked window")
    margin = min(prior.backup.placement.aperture.crossing(m, center, 2 * half)
                 for _, m in rollers)
    # Only actual rotated footprint corners can witness a failure of this bound.
    probes = center + .0035 * SIGNS[:, None, :] + corners[None, :, :]
    _, owners = gap.first_hits(parts, 1, 1, *probes.reshape(-1, 2).T)
    if any(owner != "bench" and not owner.startswith("roller-") for owner in owners):
        raise ValueError("Unexpected first hit")
    hit = np.flatnonzero(owners != "bench")
    if margin > 0 and hit.size:
        raise ValueError("Bound contradicts ray")
    return dict(bound_mm=float(1000 * margin),
                witness=None if not hit.size else dict(roller=owners[hit[0]],
                    shift_mm=(3.5 * SIGNS[hit[0] // 4]).tolist(), corner=int(hit[0] % 4)))


def study(directory):
    raw = (prior.ROOT / "workcell-pin-stagger-window-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed placement archive")
    sites = np.array(json.loads(raw)["sites_xz_m"])
    label = json.loads((prior.ROOT / "workcell-web-400-pin-retention.jsonl").read_text().splitlines()[0])
    rows = []
    for key, file in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        meshes = prior.backup.load(directory / file, label[key + "_sha256"])
        for degrees in (-.45, -.4, -.25, -.2, 0., .2, .25, .4, .45):
            centers, corners = transform(sites, degrees)
            results = [assess(meshes, center, corners) for center in centers]
            rows.append(dict(asset=key, degrees=degrees, sites=results))
    return dict(schema="daedalus.pin_yaw.v1", parent_sha256=PARENT, cases=rows,
                scope="Rotate 2 mm squares and centers together in XZ about site 1, positive X toward Z. "
                "Independent world XZ shifts up to 3.5 mm. Positive enclosing-square bound certifies clearance. "
                "Witness corners ordered (--,-+,+-,++). No witness with nonpositive bound is inconclusive. "
                "Discrete angles only. Witnesses at different sites may use different shifts.")


if __name__ == "__main__":
    print(json.dumps(study(Path(sys.argv[1])), indent=2, allow_nan=False))
