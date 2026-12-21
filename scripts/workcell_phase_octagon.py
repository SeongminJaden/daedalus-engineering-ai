"""Check diagonal depth pixels against the frozen near-contact cases."""
from collections import Counter
from hashlib import sha256
import json

import numpy as np

from scripts.workcell_phase_consensus import ROOT, PHASES, grids, load, measure, verdict, votes

PARENT = "99b8fa3b911ab5bd1a352f51c134a76b8e8292254355852c090f0a27505dabf9"


def octagon():
    axial = grids().reshape(9, 4, 25, 2)
    # Translate the fixed world-aligned square grids without rotating the camera.
    centers = np.array([[1, 1], [-1, 1], [-1, -1], [1, -1]]) * (.00998 / np.sqrt(2))
    diagonal = (axial[:, :1] - [.00998, 0]) + centers[:, None, :]
    return np.concatenate((axial, diagonal), axis=1).reshape(-1, 2)


def compare(a, b):
    cardinal = votes(a[:, :4], b[:, :4])
    diagonal = votes(a[:, 4:], b[:, 4:])
    flags = (abs(a.mean(axis=2) - b.mean(axis=2)) > .0005).any(axis=1)
    return dict(cardinal=cardinal["count"], diagonal=diagonal["count"], combined=int(flags.sum()))


def study():
    raw = (ROOT / "workcell-phase-boundary-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Unexpected boundary sweep")
    source = (ROOT / "complex-workcell-001.glb").read_bytes()
    shared = (ROOT / "workcell-reuse-001.glb").read_bytes()
    phase_raw = (ROOT / "workcell-pin-phase-400.json").read_bytes()
    if sha256(phase_raw).hexdigest() != json.loads(raw)["phase_sha256"]:
        raise ValueError("Changed phase reference")
    phase = json.loads(phase_raw)
    if sha256(source).hexdigest() != phase["source_sha256"] or sha256(shared).hexdigest() != phase["views"]["shared"]["sha256"]:
        raise ValueError("Changed scene")
    original = load(source)
    cases = [r for r in json.loads(raw)["rows"] if r["direction"] in ("XZ", "X-Z")
             and abs(r["signed_distance_um"]) in (15, 16, 18, 19)]
    rows = []
    for node in sorted({r["node"] for r in cases}):
        selected = [r for r in cases if r["node"] == node]
        observed = measure(original, shared, node, selected, grid=octagon(), score=compare)
        for old, new in zip(selected, observed, strict=True):
            if old["count"] != new["cardinal"] or abs(old["gap_um"] - new["gap_um"]) > 1e-8:
                raise ValueError("Cardinal baseline changed")
        rows.extend(observed)
    totals = {k: dict(Counter(verdict(r["gap_um"], r[k] == len(PHASES)) for r in rows))
              for k in ("cardinal", "diagonal", "combined")}
    return dict(schema="daedalus.workcell_phase_octagon.v1", parent_sha256=PARENT,
                scope="Local diagonal translations only. Each phase flags any pixel above 0.5 mm. Require all nine phases.",
                totals=totals, rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
