"""Compare sampled depth failures with continuous underside area on job 400 rail 1."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from shapely.geometry import box
import trimesh

from scripts.measure_detached_rail_depth import rail_images
from scripts.measure_rail_contact_area import DATA, horizontal_union


def compare(directory):
    hashes = json.loads((DATA / "workcell-web-400-rail-bench-contact.json").read_text())["sha256"]
    images = {}
    undersides = {}
    for asset, filename in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        path = directory / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != hashes[asset]:
            raise ValueError("Unexpected geometry for WEB job 400")
        rail, = [m for m in trimesh.load_scene(path, process=False).dump() if m.metadata["name"] == "rail-1"]
        undersides[asset] = horizontal_union(rail, rail.bounds[0, 1], -1)
        for factor in (1, 2):
            front, both = rail_images([("rail-1", rail)], -.415, shape=(1220*factor, 20*factor), pitch=.001/factor)
            images[asset, factor] = front if asset == "source" else both
    error = {}
    for factor in (1, 2):
        source, exported = images["source", factor], images["export", factor]
        if not (np.isfinite(source).all() and np.isfinite(exported).all()):
            raise ValueError("Unexpected missing depth sample")
        error[factor] = exported - source > .030
    starts = np.flatnonzero(np.lib.stride_tricks.sliding_window_view(error[1].all(axis=0), 10).all(axis=1))
    windows = []
    for start in starts.tolist():
        left = -35 + start
        rect = box(left, -425, left+10, -405)
        windows.append(dict(x_min_mm=left, x_max_mm=left+10,
                            source_underside_mm2=rect.intersection(undersides["source"]).area,
                            export_underside_mm2=rect.intersection(undersides["export"]).area,
                            fine_samples_within_30mm=int((~error[2][:, 2*start:2*(start+10)]).sum())))
    return dict(job=400, rail="rail-1", sha256=hashes, z_bounds_mm=[-425, -405],
                window_area_mm2=200, coarse_samples_per_window=200, fine_samples_per_window=800, windows=windows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    print(json.dumps(compare(parser.parse_args().workcell), indent=2, allow_nan=False))
