"""Minimize the WEB 400 regression set that exposes every omitted direction."""
import json

import numpy as np

from scripts.workcell_jaw_grid import ANGLES, AXES, BOUND, TRAVEL, approach, fixtures, lattice, read

PARENT = "b70ddd0952701b31f6794189d34a72beb54b606d9b63ed7bb60d2740de56653a"
ERROR = 5


def cover(rows):
    """Shortest list of site-origin trials, breaking ties in input order."""
    best = {0: ()}
    for i, row in enumerate(rows):
        mask = sum(1 << ANGLES.index(a) for a in row["omissions_deg"])
        for known, chosen in list(best.items()):
            proposal = chosen+(i,)
            old = best.get(known | mask)
            if old is None or (len(proposal), proposal) < (len(old), old):
                best[known | mask] = proposal
    if 15 not in best:
        raise ValueError("Incomplete direction coverage")
    return [rows[i] for i in best[15]]


def enumerate_site(target, normals, room, jaws, pins):
    gap = (room-pins@normals.T).min(axis=1)-ERROR
    clear = pins[gap >= 1]
    squared = ((jaws[:, None]-clear)**2).sum(axis=2)
    reachable = np.flatnonzero(squared.min(axis=1) <= (TRAVEL-2*ERROR)**2)
    errors = abs(jaws@AXES.T-target)+ERROR
    peak = float(errors[reachable].max(axis=1).min())
    witnesses = []
    if peak > 100:
        for axis, angle in enumerate(ANGLES):
            ok = (np.delete(errors[reachable], axis, axis=1) <= 100).all(axis=1)
            candidates = reachable[ok]
            if not len(candidates):
                continue
            j = candidates[errors[candidates, axis].argmin()]
            p = clear[squared[j].argmin()]
            witnesses.append(dict(omitted_deg=angle, jaw_um=jaws[j].tolist(), pin_um=p.tolist(),
                                  peak_by_axis_um=errors[j].tolist(),
                                  worst_travel_um=float(np.linalg.norm(jaws[j]-p)+2*ERROR)))
    return peak, witnesses


def study():
    prior = json.loads(read("workcell-web-400-jaw-minimum.json", PARENT))
    triples = [r for r in prior["rows"] if len(r["angles_deg"]) == 3]
    names = set().union(*(r["sites"] for r in triples))
    origins = prior["origins_um"]
    grids = [(lattice(BOUND, o), lattice(20, o)) for o in origins]
    cases = []
    for name, key, target, mesh, offset, normals, room in fixtures():
        if name not in names or key != "export":
            continue
        for origin, grid in zip(origins, grids, strict=True):
            peak, witnesses = enumerate_site(target, normals, room, *grid)
            if not witnesses:
                continue
            for witness in witnesses:
                point = np.array(witness["pin_um"])
                direction = normals[np.argmin(room-normals@point)]
                if approach(mesh, (offset+point+ERROR*direction)*1e-6) is not None:
                    raise ValueError("Pin sweep failed")
            cases.append(dict(name=name, origin_um=origin, four_peak_um=peak, witnesses=witnesses,
                              omissions_deg=[w["omitted_deg"] for w in witnesses]))
    for row in triples:
        missing, = set(ANGLES)-set(row["angles_deg"])
        if sum(missing in c["omissions_deg"] for c in cases) != row["extra_accepts"]:
            raise ValueError("Direct enumeration disagrees with archived triple")
    common = []
    for origin in origins:
        at_origin = [c for c in cases if c["origin_um"] == origin]
        if set().union(*(r["omissions_deg"] for r in at_origin)) == set(ANGLES):
            common.append(cover(at_origin))
    return dict(schema="daedalus.jaw_witnesses.v1", parent_sha256=PARENT,
                minimum=cover(cases), common_origin_trials=[dict(origin_um=group[0]["origin_um"],
                    names=[c["name"] for c in group]) for group in common],
                full_coverage_origins=len(common), candidate_count=len(cases),
                scope="One trial fixes a site and grid origin. Each omitted direction permits its own "
                      "command. Direct enumeration uses the original 5 µm grid and error, 80 µm travel "
                      "and source pin. Minimum over the 25 archived origins only.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
