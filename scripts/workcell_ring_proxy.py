"""Use visual guidance with a separate source-derived bushing collision layer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np

from scripts.workcell_ring_grid import (ROOT, EXPORT, SOURCE, OFFSETS, bushings, directions,
                                        guided_margin_um, load)
from scripts.workcell_ring_stock import GRID, screen

PROXY = "5703db71e9ae0ffaf0cf7c6415aca9562bb585d14cca00223b80ba761e8a1b97"
STOCK = "af8d7c38c4f2ffc821fcbece09760d156cb4a846f3823972f1241d003bc9c22e"


def vertex_bound_um(original, proxy):
    if not np.array_equal(original.faces, proxy.faces) or original.vertices.shape != proxy.vertices.shape:
        raise ValueError("Vertex correspondence required")
    bound = float(np.linalg.norm(proxy.vertices-original.vertices, axis=1).max()*1e6)
    if not np.isfinite(bound):
        raise ValueError("Invalid proxy placement")
    return bound


def compare(original, visual, proxy, source_margins):
    pivot = original.bounds.mean(axis=0)
    pivot[1] = .787
    bound = vertex_bound_um(original, proxy)
    slopes = directions(visual, pivot)
    values = np.array([guided_margin_um(proxy, pivot, s, 9.6) for s in slopes])
    residual = abs(values-source_margins)
    if not np.isfinite(residual).all() or residual.max() > bound + 1e-6:
        raise ValueError("Projected margin outside vertex bound")
    return dict(vertex_bound_um=bound, max_margin_error_um=float(residual.max()), margins_um=values.tolist())


def study(path):
    layer = load("workcell-bushing-collision-v1.json", PROXY)
    grid = load("workcell-ring-grid-v1.json", GRID)
    stock = load("workcell-ring-stock-v1.json", STOCK)
    source = ROOT / "complex-workcell-001.glb"
    collision = ROOT / "workcell-bushing-collision-v1.glb"
    for file, key in ((source, "source_sha256"), (path, "visual_sha256"), (collision, "collision_sha256")):
        if sha256(file.read_bytes()).hexdigest() != layer[key]:
            raise ValueError("Unexpected source, visual or collision asset")
    if (layer["source_sha256"] != SOURCE or layer["visual_sha256"] != EXPORT
            or grid["offsets_xz_um"] != list(map(list, OFFSETS)) or stock["grid_sha256"] != GRID):
        raise ValueError("Incompatible registration controls")
    original, visual, proxy = map(bushings, (source, path, collision))
    names = sorted(grid["placements"])
    if not original.keys() == visual.keys() == proxy.keys() == set(names):
        raise ValueError("Different placement sets")
    reference = np.array([grid["placements"][k]["margins_um"] for k in names])
    rows = {k: compare(original[k], visual[k], proxy[k], reference[i,:,1]) for i,k in enumerate(names)}
    actual = np.array([rows[k]["margins_um"] for k in names])
    bounds = np.array([rows[k]["vertex_bound_um"] for k in names])[:, None]
    reserve, plus = stock["radial_reserve_um"], stock["od_plus_um"]
    candidates = [c["nominal_mm"] for c in stock["settings"][-1]["export_guided"]["candidates"]]
    results = screen(names, grid["offsets_xz_um"], actual, candidates, reserve, plus)
    for row in results["candidates"]:
        threshold = reserve + (row["nominal_mm"]*1000+plus-19200)/2
        row["changed_vs_source"] = int(((actual >= threshold) != (reference[:,:,1] >= threshold)).sum())
        row["changed_vs_visual"] = int(((actual >= threshold) != (reference[:,:,0] >= threshold)).sum())
        row["inside_error_band"] = int((abs(reference[:,:,1]-threshold) <= bounds+1e-6).sum())
    return dict(schema="daedalus.ring_proxy.v1", layer_sha256=PROXY, grid_sha256=GRID,
                stock_sha256=STOCK, offsets_xz_um=grid["offsets_xz_um"], pin_diameter_mm=19.2,
                radial_reserve_um=reserve, od_plus_um=plus, screen=results, placements=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    print(json.dumps(study(parser.parse_args().export), indent=2, allow_nan=False))
