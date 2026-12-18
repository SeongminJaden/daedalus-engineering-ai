"""Test the archived three-shift control on unseen barrel azimuths."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_workcell_contour import margin, meshes
from scripts.check_workcell_fixed_rays import probes
from scripts.compare_bushing_triangle_counts import connect_meridians


def compare(data, archive=None):
    raw = (data / "workcell-web-400-asymmetric.json").read_bytes()
    fit = json.loads(raw)
    models = dict(meshes(data, archive))
    source = models["source"]
    indices = np.arange(34) * 128 // 34
    models["control"] = connect_meridians(source, (indices + fit["phase"] + fit["steps"]) % 128)
    cuts = trimesh.intersections.mesh_plane(source, [0, 1, 0], [0, .770, 0])[:, :, [0, 2]]
    angles = sorted(set(range(180, 360)) - {180, 190, 270, 280})
    masks = {}
    for name, mesh in models.items():
        triangles = mesh.triangles
        hits = []
        for angle in angles:
            for side, point in zip(("left", "right"), probes(cuts, angle, 25), strict=True):
                hit = margin(triangles, point, angle, side)["depth_um"] is not None
                hits.append("1" if hit else "0")
        masks[name] = "".join(hits)
    if "0" in masks["source"]:
        raise ValueError("Source ray missed the barrel")
    return dict(fit_sha256=hashlib.sha256(raw).hexdigest(), azimuth_deg=angles,
                inset_um=25, elevation_deg=30, side_order=["left", "right"], masks=masks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path)
    print(json.dumps(compare(Path("docs/physical_ai"), parser.parse_args().archive), indent=2))
