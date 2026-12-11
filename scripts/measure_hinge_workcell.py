"""Cross two hinge replays with two workcell meshes under one inspection mount."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import depth_map
from scripts.prepare_hinge_datum import replay


def measure(hinge_dir, cell_dir, restored=None):
    inputs = {}
    samples = []
    for cell in ("workcell.glb", "decoded.glb"):
        path = cell_dir / cell
        inputs[cell] = hashlib.sha256(path.read_bytes()).hexdigest()
        scene = trimesh.load_scene(path, process=False)
        meshes = [(mesh.metadata["name"], mesh) for mesh in scene.dump()]
        paths = [hinge_dir / "right-hinge.glb", hinge_dir / "right-hinge.low.glb"]
        if restored is not None:
            paths.append(restored)
        for path in paths:
            hinge = path.name
            inputs[hinge] = hashlib.sha256(path.read_bytes()).hexdigest()
            _, tip_mm = replay(path)
            # Mount local +X along cell +X, local +Y along cell +Z.
            x, z = np.array([.145, -.620]) + tip_mm[:2] / 1000
            parts = []
            for name, mesh in meshes:
                lower, upper = mesh.bounds[:, [0, 2]]
                if np.all(lower <= [x+.001, z+.001]) and np.all(upper >= [x-.001, z-.001]):
                    parts.append((name, mesh))
            depth, owners = depth_map(parts, [x, 0., z], 1, 1, pitch=.001, resolution=(3, 3))
            if not np.isfinite(depth).all():
                raise ValueError("Inspection footprint contains a missed ray")
            samples.append(dict(cell=cell, hinge=hinge, center_xz_m=[x, z],
                                first_hits=dict(Counter(owners.ravel())),
                                top_y_mm=[1000*depth.min(), 1000*depth.max()]))
    return dict(sha256=inputs, samples=samples)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hinge_dir", type=Path)
    parser.add_argument("cell_dir", type=Path)
    parser.add_argument("--restored", type=Path, help="Optional locally rebased hinge control")
    args = parser.parse_args()
    print(json.dumps(measure(args.hinge_dir, args.cell_dir, args.restored), indent=2))
