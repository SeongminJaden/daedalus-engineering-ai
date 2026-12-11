"""Measure vertical rail sections on the full workcell and its isolated derivative."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def section(parts, x, z):
    """Pair top and bottom at each identical ray before reducing a 4 by 4 patch."""
    top, _ = depth_map(parts, [x, .8, z], 1, 1, .0005, (4, 4))
    reverse, _ = depth_map(parts, [x, .8, z], 1, -1, .0005, (4, 4))
    bottom = -reverse
    hit = np.isfinite(top) & np.isfinite(bottom)
    if not hit.all():
        raise ValueError("Expected each probe to intersect the named rail")
    paired = top - bottom > 1e-9
    result = dict(top_mm=float(1000*np.median(top)), paired_rays=int(paired.sum()),
                  coincident_rays=int((~paired).sum()))
    # Opposing first hits can land on the same face of an open return.
    # A complete section requires two distinct surface heights on all 16 rays.
    if paired.all():
        result.update(bottom_mm=float(1000*np.median(bottom)), thickness_mm=float(1000*np.median(top-bottom)),
                      midplane_mm=float(500*np.median(top+bottom)))
    return result


def compare(directory, job):
    if job == 405:
        expected = json.loads((DATA / "roller-web-405-visibility.json").read_text())["sha256"]
        stem = "roller-12"
    else:
        record = json.loads((DATA / "workcell-web-400.json").read_text())["geometry"]
        expected = {k: record[k]["sha256"] for k in ("source", "export")}
        stem = "workcell"
    rows = []
    for asset, filename in (("source", stem+".glb"), ("export", stem+"_glb.low.glb")):
        path = directory / filename
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected[asset]:
            raise ValueError("Unexpected rail assembly geometry")
        scene = trimesh.load_scene(path, process=False)
        meshes = [(m.metadata["name"], m) for m in scene.dump()]
        for side, z in enumerate((.015, -.415)):
            name = f"rail-{side}"
            rail = [item for item in meshes if item[0] == name]
            if len(rail) != 1:
                raise ValueError(f"Expected one mesh named {name}")
            for x in np.arange(0, 1.151, .05):
                rows.append(dict(asset=asset, rail=name, x_m=round(float(x), 6), z_m=z,
                                 **section(rail, x, z)))
    return dict(job=job, sha256=expected, pitch_mm=.5, patch_shape=[4, 4], sections=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workcell", type=Path)
    parser.add_argument("roller", type=Path)
    args = parser.parse_args()
    print(json.dumps([compare(args.workcell, 400), compare(args.roller, 405)], allow_nan=False))
