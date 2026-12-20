"""Bound horizontal proxy translation and verify a failing displacement on WEB 400."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_ring_proxy import ROOT, PROXY, OFFSETS, bushings, directions, guided_margin_um, load

REFERENCE = "646f091594267795b546d7923c73573baa8231fdb99e153fd893545b0594199f"


def adverse_direction(mesh, pivot, slope):
    """Find a lateral translation that moves the nearest projected edge toward the pin."""
    axis = np.array([-slope[0], 1., -slope[1]])
    axis /= np.linalg.norm(axis)
    projection = np.eye(3) - np.outer(axis, axis)
    triangles = (mesh.triangles-pivot) @ projection
    edges = np.roll(triangles, -1, axis=1)-triangles
    squared = (edges*edges).sum(axis=2)
    t = np.divide(-(edges*triangles).sum(axis=2), squared, out=np.zeros_like(squared), where=squared>0)
    points = (triangles + np.clip(t, 0, 1)[..., None]*edges).reshape(-1, 3)
    nearest = points[np.linalg.norm(points, axis=1).argmin()]
    # Add a component along the pin to keep the translation in the XZ plane.
    shift = -nearest + axis * (nearest[1]/axis[1])
    shift[1] = 0.
    if not np.isfinite(shift).all() or np.linalg.norm(shift) == 0:
        raise ValueError("No finite lateral direction")
    return shift/np.linalg.norm(shift)


def study(path):
    ref = load("workcell-ring-proxy-v1.json", REFERENCE)
    layer = load("workcell-bushing-collision-v1.json", PROXY)
    source, proxy = ROOT/"complex-workcell-001.glb", ROOT/"workcell-bushing-collision-v1.glb"
    for p, key in ((source, "source_sha256"), (path, "visual_sha256"), (proxy, "collision_sha256")):
        if sha256(p.read_bytes()).hexdigest() != layer[key]:
            raise ValueError("Expected archived workcell assets")
    if ref["offsets_xz_um"] != list(map(list, OFFSETS)):
        raise ValueError("Different inspection grid")
    radius = (19.10+ref["od_plus_um"]/1000)/2
    reserve = ref["radial_reserve_um"]
    extra = (ref["pin_diameter_mm"]/2-radius)*1000-reserve
    minimum, name, index = min((m+extra, k, j) for k, r in ref["placements"].items()
                               for j, m in enumerate(r["margins_um"]))
    if minimum <= 0:
        raise ValueError("Stock already fails at zero translation")
    pivot = bushings(source)[name].bounds.mean(axis=0)
    pivot[1] = .787
    slope = directions(bushings(path)[name], pivot)[index]
    mesh = bushings(proxy)[name]
    direction = adverse_direction(mesh, pivot, slope)
    def replay(distance_um):
        # Moving the pivot in the opposite direction leaves relative geometry unchanged.
        shifted = pivot-direction*distance_um*1e-6
        return guided_margin_um(mesh, shifted, slope, radius)-reserve
    lower = np.floor(minimum*100)/100
    upper = lower+.01
    if abs(replay(0)-minimum)>1e-6 or replay(lower)<0 or replay(upper)>=0:
        raise ValueError("Translation bracket failed")
    return dict(schema="daedalus.proxy_translation.v1", reference_sha256=REFERENCE, layer_sha256=PROXY,
                nominal_mm=19.1, maximum_diameter_mm=2*radius, reserve_um=reserve,
                minimum_surplus_um=minimum, safe_norm_um=lower, failing_norm_um=upper,
                placement=name, probe_offset_xz_um=OFFSETS[index], slope_xz=slope.tolist(),
                translation_unit_xz=direction[[0,2]].tolist(),
                surplus_at_safe_um=replay(lower), surplus_at_failure_um=replay(upper))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
