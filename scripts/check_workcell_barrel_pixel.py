"""Supersample a 100 µm square around the job 400 barrel recovery probes."""
import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import trimesh

from scripts.check_workcell_barrel_occlusion import TARGET
from scripts.check_workcell_fixed_rays import probes, section
from scripts.measure_roller_visibility import first_hits


def grids(parts, point, angle, pitch):
    t, e = np.deg2rad([angle, 30])
    right = np.array([np.cos(t), 0., np.sin(t)])
    view = np.array([-np.sin(t)*np.cos(e), np.sin(e), np.cos(t)*np.cos(e)])
    frame = np.column_stack((right, np.cross(view, right), view))
    candidates = []
    for name, triangles in parts:
        local = (triangles - point) @ frame
        xy = local[:, :, :2]
        keep = ((xy.min(axis=1) <= pitch/2) & (xy.max(axis=1) >= -pitch/2)).all(axis=1)
        if keep.any():
            candidates.append((name, SimpleNamespace(triangles=local[keep])))
    for n in (33, 65, 129):
        grid = (np.arange(n) - n//2) * (pitch/n)
        yield n, *first_hits(candidates, 2, 1, *np.meshgrid(grid, grid))


def footprint(parts, point, angle, pitch):
    rows = []
    for n, depth, owners in grids(parts, point, angle, pitch):
        if not np.isfinite(depth).all():
            raise ValueError("Incomplete footprint")
        rows.append(dict(n=n, counts=dict(Counter(owners.flat)), center=owners[n//2, n//2],
                         median_mm=round(float(np.median(depth)*1000), 6),
                         mean_mm=round(float(depth.mean()*1000), 6)))
    return rows


def compare(data, decoded=None):
    reference = json.loads((data/"workcell-web-400-barrel-recovery.json").read_text())
    plan = json.loads((data/"workcell-web-400-barrel-holdout.json").read_text())
    paths = {"workcell.glb": data/"complex-workcell-001.glb"}
    if decoded is not None:
        paths["decoded.glb"] = decoded
    report = dict(pitch_um=100, inset_um=100, elevation_deg=30)
    for key, path in paths.items():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != reference[key]["sha256"]:
            raise ValueError("Changed assembly")
        scene = trimesh.load_scene(path, process=False)
        if key == "workcell.glb":
            cuts = section(scene)[TARGET]
        parts = []
        for node in scene.graph.nodes_geometry:
            matrix, geometry = scene.graph[node]
            parts.append((node, scene.geometry[geometry].copy().apply_transform(matrix).triangles))
        rows = []
        for angle in [*range(245, 254), 274]:
            side = "left" if angle == 274 else "right"
            index = plan["side_order"].index(side)
            point = list(probes(cuts, angle, report["inset_um"]))[index]
            samples = footprint(parts, point, angle, report["pitch_um"]*1e-6)
            expected = reference[key]["first_hits"][2*plan["azimuth_deg"].index(angle)+index][0]
            if any(s["center"] != expected for s in samples):
                raise ValueError("Center differs from prior first hit")
            rows.append(dict(angle=angle, side=side, samples=samples))
        report[key] = dict(sha256=digest, rows=rows)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decoded", type=Path)
    print(json.dumps(compare(Path("docs/physical_ai"), parser.parse_args().decoded), indent=2, allow_nan=False))
