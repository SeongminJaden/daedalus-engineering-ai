"""Replay the job 415 local witness and alternative ring fits with a fixed CAD pivot."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_bushing_context import guided_margin_um, ring_alignments
from scripts.workcell_probe_insertion import GRID_UM, ROOT, ROTATIONS, SPANS, load, world_slopes

LOCAL = "03799dd4003c6cd7924a6553a89d977b761105a7b9834b9ccc933104b13bd3f8"
RING = "a93616365303b67f5fddd51be45126eaffd31ba45c71e8614b8ef0578f345164"


def evaluate(original, candidate):
    center = original.bounds.mean(axis=0)[[0, 2]]
    pivot = np.array([center[0], .787, center[1]])
    rows = []
    for dx, dz in product(GRID_UM, repeat=2):
        shift = np.array([dx, dz])*1e-6
        slope = world_slopes(candidate, center + shift, 15)[SPANS.index(4), ROTATIONS.index(40)]
        methods = {"local": [guided_margin_um(m, pivot, slope, 9.6) for m in (candidate, original)]}
        for fit in ring_alignments(candidate, original, pivot, probe_shift_m=shift)["fits"]:
            sites = fit["sites"]
            methods[f"ring{len(sites)}_phase{sites[0]}"] = [
                fit["margin_on_own_mesh_um"], fit["margin_on_source_um"]]
        rows.append(dict(offset_xz_um=[dx, dz], margins_um=methods))
    return rows


def summarize(rows):
    result = {}
    for name in rows[0]["margins_um"]:
        v = np.array([row["margins_um"][name] for row in rows])
        if not np.isfinite(v).all():
            raise ValueError("Nonfinite clearance")
        result[name] = dict(minimum_um=v.min(axis=0).tolist(), blocked=(v <= 0).sum(axis=0).tolist())
    return result


def study(path):
    source = ROOT / "isolated-bushing-415-source.glb"
    ref = load("bushing-web-415-ring-plane.json", RING)
    local = load("workcell-probe-insertion-v1.json", LOCAL)
    for key, file in (("source", source), ("isolated", path)):
        if sha256(file.read_bytes()).hexdigest() != ref[key]["sha256"]:
            raise ValueError("Expected archived job 415")
    rows = evaluate(*(trimesh.load_scene(p, process=False).to_mesh() for p in (source, path)))
    lookup = {tuple(row["offset_xz_um"]): row["margins_um"] for row in rows}
    for fit in ref["isolated"]["ring_plane"]["fits"]:
        sites = fit["sites"]
        old = [fit["margin_on_own_mesh_um"], fit["margin_on_source_um"]]
        if not np.allclose(lookup[0, 0][f"ring{len(sites)}_phase{sites[0]}"], old, rtol=0, atol=1e-6):
            raise ValueError("Centered fit drift")
    for i, key in enumerate(("export", "source")):
        old = local["results"]["isolated415"][key]["worst_unflagged"]
        if abs(lookup[tuple(old["offset_xz_um"])]["local"][i]-old["margin_um"]) > 1e-6:
            raise ValueError("Local witness drift")
    return dict(schema="daedalus.ring_registration.v1", local_sha256=LOCAL, ring_sha256=RING,
                margin_order=["export", "source"], pin_diameter_mm=19.2,
                local=dict(site=15, span_mm=4, rotation_deg=40), ring_radius_mm=15,
                summary=summarize(rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("isolated", type=Path)
    print(json.dumps(study(parser.parse_args().isolated), indent=2, allow_nan=False))
