"""Compare a local depth flag with directed pin clearance at the same probe settings."""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_bushing_context import guided_margin_um
from scripts.workcell_orientation_rotation import depth_differences
from scripts.workcell_probe_transfer import ROOT, GRID_UM, SPANS, ROTATIONS, bushings, load

TRANSFER = "ae4e5053674e61e4d0cb68d9b8e066699734966f2f9ef9608919b1d6e9f977db"
GUIDED = "ea906c45ca5115191bd30defb1f7d1a855359155c60e5b0ac26ae49f63fae634"


def world_slopes(mesh, center, site):
    dx, dz, span = depth_differences(mesh, center)
    a, b = dx/span, dz/span
    t = np.deg2rad(ROTATIONS)
    return np.stack([a[site]*np.cos(t)-b[site]*np.sin(t),
                     a[site]*np.sin(t)+b[site]*np.cos(t)], axis=-1)


def tally(flags, margins):
    if flags.shape != margins.shape or not np.isfinite(margins).all():
        raise ValueError("Unpaired or invalid margins")
    return dict(above_blocked=int((flags & (margins <= 0)).sum()),
                above_clear=int((flags & (margins > 0)).sum()),
                within_blocked=int((~flags & (margins <= 0)).sum()),
                within_clear=int((~flags & (margins > 0)).sum()))


def evaluate(original, candidate, site):
    center = original.bounds.mean(axis=0)[[0, 2]]
    pivot = np.array([center[0], .787, center[1]])
    offsets = list(product(GRID_UM, repeat=2))
    slopes = np.stack([world_slopes(candidate, center+np.array(d)*1e-6, site) for d in offsets])
    angles = np.degrees(np.arctan(np.linalg.norm(slopes, axis=-1)))
    flags = angles > 5
    result = dict(above_by_offset=flags.sum(axis=(1, 2)).tolist())
    for key, mesh in (("export", candidate), ("source", original)):
        margins = np.array([guided_margin_um(mesh, pivot, s, 9.6)
                            for s in slopes.reshape(-1, 2)]).reshape(flags.shape)
        missed = ~flags & (margins <= 0)
        witness = None
        if missed.any():
            i, j, k = np.unravel_index(np.where(missed, margins, np.inf).argmin(), flags.shape)
            witness = dict(offset_xz_um=offsets[i], span_mm=SPANS[j], rotation_deg=ROTATIONS[k],
                           tilt_deg=float(angles[i,j,k]), margin_um=float(margins[i,j,k]))
        result[key] = dict(counts=tally(flags, margins), worst_unflagged=witness,
                           vertical_um=guided_margin_um(mesh, pivot, [0., 0.], 9.6),
                           baseline_um=float(margins[offsets.index((0,0)), SPANS.index(1), 0]))
    return result


def study(workcell, isolated):
    ref = load("workcell-probe-transfer-v1.json", TRANSFER)
    guided = load("bushing-web-415-guided-pin.json", GUIDED)
    source = ROOT / "complex-workcell-001.glb"
    for key, path in (("source400", source), ("export400", workcell), ("export415", isolated)):
        if sha256(path.read_bytes()).hexdigest() != ref["sha256"][key]:
            raise ValueError("Unexpected geometry")
    parts, returned = bushings(source), bushings(workcell)
    name, other, site = ref["reference"], ref["placement"], ref["site"]
    rows = {}
    for key, part, mesh, prior in (("reference400", name, returned[name], None),
                                   ("placement400", other, returned[other], "workcell"),
                                   ("isolated415", other, trimesh.load_scene(isolated, process=False).to_mesh(), "isolated")):
        row = evaluate(parts[part], mesh, site)
        if row["above_by_offset"] != ref["results"][key]["above_by_offset"]:
            raise ValueError("Tilt counts changed")
        if prior:
            base = guided[prior]["guided_pin"]["per_site"][site]
            for target, field in (("source", "margin_on_source_um"), ("export", "margin_on_own_mesh_um")):
                if abs(row[target]["baseline_um"] - base[field]) > 1e-6:
                    raise ValueError("Baseline margin changed")
        rows[key] = row
    return dict(schema="daedalus.probe_insertion.v1", transfer_sha256=TRANSFER, guided_sha256=GUIDED,
                site=site, pin_diameter_mm=19.2, pivot_y_m=.787, threshold_deg_exclusive=5, results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    parser.add_argument("isolated", type=Path)
    args = parser.parse_args()
    print(json.dumps(study(args.workcell, args.isolated), indent=2, allow_nan=False))
