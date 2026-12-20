"""Replay the isolated inspection layouts on the same placement from WEB 400."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_orientation_signals import SOURCE, EXPORT, bushings
from scripts.workcell_ring_registration import ROOT, RING, evaluate, load, summarize

ISOLATED = "1c340e76f69fa0a104256bca7c9ba70e394f97a4704bbaa6f6f4bbe0a557528d"


def transitions(before, after):
    """Count paired changes separately on each export and the common source bore."""
    def index(rows):
        data = {tuple(r["offset_xz_um"]): r["margins_um"] for r in rows}
        if not data or len(data) != len(rows):
            raise ValueError("Empty or duplicate offsets")
        return data

    a, b = index(before), index(after)
    if a.keys() != b.keys():
        raise ValueError("Different registration offsets")
    methods = next(iter(a.values())).keys()
    if any(row.keys() != methods for row in (*a.values(), *b.values())):
        raise ValueError("Different layouts")
    results = {}
    for name in methods:
        margins = np.array([[a[k][name], b[k][name]] for k in a])
        if margins.shape != (len(a), 2, 2) or not np.isfinite(margins).all():
            raise ValueError("Invalid paired margins")
        x, y = margins[:, 0] > 0, margins[:, 1] > 0
        results[name] = dict(clear_to_blocked=(x & ~y).sum(axis=0).tolist(),
                             blocked_to_clear=(~x & y).sum(axis=0).tolist(),
                             both_clear=(x & y).sum(axis=0).tolist(),
                             both_blocked=(~x & ~y).sum(axis=0).tolist())
    return results


def study(path):
    source = ROOT / "complex-workcell-001.glb"
    if sha256(source.read_bytes()).hexdigest() != SOURCE or sha256(path.read_bytes()).hexdigest() != EXPORT:
        raise ValueError("Expected archived job 400")
    prior = load("workcell-ring-registration-v1.json", ISOLATED)
    ref = load("bushing-web-415-ring-plane.json", RING)
    name = "bushing-3-0"
    part = bushings(source)[name]
    isolated = ROOT / "isolated-bushing-415-source.glb"
    if sha256(isolated.read_bytes()).hexdigest() != ref["source"]["sha256"]:
        raise ValueError("Isolated source drift")
    original = bushings(isolated)[name]
    if not (np.array_equal(part.vertices, original.vertices) and np.array_equal(part.faces, original.faces)):
        raise ValueError("Placement changed")
    rows = evaluate(part, bushings(path)[name])
    zero, = [r["margins_um"] for r in rows if r["offset_xz_um"] == [0, 0]]
    for fit in ref["workcell"]["ring_plane"]["fits"]:
        sites = fit["sites"]
        key = f"ring{len(sites)}_phase{sites[0]}"
        expected = [fit["margin_on_own_mesh_um"], fit["margin_on_source_um"]]
        if not np.allclose(zero[key], expected, rtol=0, atol=1e-6):
            raise ValueError("Workcell baseline drift")
    return dict(schema="daedalus.ring_transfer.v1", isolated_sha256=ISOLATED, ring_sha256=RING,
                source_sha256=SOURCE, export_sha256=EXPORT, placement=name,
                margin_order=prior["margin_order"], local=prior["local"], pin_diameter_mm=prior["pin_diameter_mm"],
                ring_radius_mm=prior["ring_radius_mm"], summary=summarize(rows),
                transitions_415_to_400=transitions(prior["rows"], rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    print(json.dumps(study(parser.parse_args().workcell), indent=2, allow_nan=False))
