"""Find the smallest fixed directional screen reproducing all workcell decisions."""
import json

import numpy as np

from scripts.workcell_jaw_pairs import ANGLES, AXES, BOUND, ERROR, fixtures, lattice, reachable, read

PARENT = "c6e70138a94122f2eda7a17ea3142a0a9dfebd7b018d736397e70dbcc3050d38"
FULL = 15


def decisions(residuals):
    # A subset must hold at one common jaw command.
    masks = (residuals <= 100) @ np.array([1, 2, 4, 8])
    candidates = np.arange(1, FULL+1)
    return ((np.unique(masks)[:, None] & candidates) == candidates).any(axis=0)


def study():
    pairs = json.loads(read("workcell-web-400-jaw-pairs.json", PARENT))
    control = json.loads(read("workcell-web-400-jaw-orthogonal.json", pairs["parent_sha256"]))
    origins = control["origins_um"]
    grids = [(lattice(BOUND, o), lattice(20, o)) for o in origins]
    counts = np.zeros((FULL, len(origins)), dtype=int)
    failures = [{} for _ in range(FULL)]
    missed = [{} for _ in range(FULL)]
    witnesses = {}
    for name, key, target, _, _, normals, room in fixtures():
        for index, (jaws, pins) in enumerate(grids):
            valid = reachable(jaws, pins, (room-pins@normals.T).min(axis=1))
            residuals = abs(valid@AXES.T-target)+ERROR
            passed = decisions(residuals)
            if key == "source":
                if not passed.all():
                    raise ValueError("Source screen changed")
                continue
            counts[:, index] += passed
            for i in np.flatnonzero(~passed):
                failures[i].setdefault(name, []).append(index)
            if passed[-1]:
                continue
            for i in np.flatnonzero(passed):
                missed[i].setdefault(name, []).append(index)
                omitted = FULL ^ (int(i)+1)
                if omitted.bit_count() != 1 or omitted in witnesses:
                    continue
                axis = omitted.bit_length()-1
                keep = np.flatnonzero((np.delete(residuals, axis, axis=1) <= 100).all(axis=1))
                best = keep[residuals[keep, axis].argmin()]
                witnesses[omitted] = dict(omitted_deg=ANGLES[axis], name=name, origin_index=index,
                                           jaw_um=valid[best].tolist(), peak_by_axis_um=residuals[best].tolist())
    rows = []
    for mask in range(1, FULL+1):
        selected = [a for i,a in enumerate(ANGLES) if mask & (1 << i)]
        row = dict(angles_deg=selected, passes=counts[mask-1].tolist(),
                   extra_accepts=sum(map(len, missed[mask-1].values())), sites=sorted(missed[mask-1]))
        if len(selected) == 2:
            previous, = [r for r in pairs["rows"] if r["angles_deg"] == selected]
            if (previous["export_counts"] != row["passes"] or
                    previous["failed_origins_by_site"] != failures[mask-1] or
                    previous["unavoidable_omissions"] != row["extra_accepts"]):
                raise ValueError("Pair control changed")
        rows.append(row)
    size = min(len(r["angles_deg"]) for r in rows if not r["extra_accepts"])
    return dict(schema="daedalus.jaw_minimum.v1", parent_sha256=PARENT, rows=rows,
                minimum_size=size, witnesses=list(witnesses.values()), origins_um=origins,
                scope="All nonempty subsets of 0, 45, 90 and 135 degrees at the same 25 grid origins. "
                      "5 µm pitch and error radius, 80 µm travel. Extra accepts relative to four directions.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
