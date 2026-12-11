"""First triangle contact under the job 407 source stroke, locally reapplied."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog
import trimesh


def first_contact(moving, fixed, stroke_mm):
    """Minimize stroke fraction subject to coincidence of two triangle points."""
    best = None
    for i, a in enumerate(moving):
        for j, b in enumerate(fixed):
            # Three nonnegative weights per triangle, each triplet sums to one.
            matrix = np.zeros((5, 7))
            matrix[:3, :3] = a.T
            matrix[:3, 3:6] = -b.T
            matrix[:3, 6] = stroke_mm
            matrix[3, :3] = matrix[4, 3:6] = 1
            sol = linprog([0] * 6 + [1], A_eq=matrix, b_eq=[0, 0, 0, 1, 1],
                          bounds=(0, 1), method="highs")
            if sol.status == 2:
                continue
            if not sol.success:
                raise ValueError(sol.message)
            if best is None or sol.fun < best["stroke_fraction"]:
                pa = sol.x[:3] @ a + sol.fun * stroke_mm
                pb = sol.x[3:6] @ b
                if np.linalg.norm(pa - pb) > 1e-6:
                    raise ValueError("Contact points disagree")
                best = dict(stroke_fraction=sol.fun, carriage_face=i, stop_face=j,
                            point_mm=pb.tolist())
    return best


def compare(directory):
    reference = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai"
                            / "animated-slide-web-407.json").read_text())
    result = dict(job=407, stroke_mm=[50, 0, 0], stroke_duration_s=1)
    for key, filename in (("source", "animated-slide.glb"), ("export", "animated-slide_glb.low.glb")):
        path = directory / filename
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != reference[key]["sha256"]:
            raise ValueError(f"Unexpected {key} GLB")
        scene = trimesh.load_scene(path, process=False)
        triangles = []
        for name in ("carriage", "stop"):
            transform, geometry = scene.graph[name]
            mesh = scene.geometry[geometry].copy().apply_transform(transform)
            triangles.append(mesh.triangles * 1000)
        stroke = np.asarray(result["stroke_mm"])
        contact = first_contact(*triangles, stroke)
        if contact is None or first_contact(*triangles, np.zeros(3)) is not None:
            raise ValueError("Expected a separated rest pose and contact during positive stroke")
        result[key] = dict(sha256=digest, first_contact_under_source_stroke=contact)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.directory), indent=2, allow_nan=False))
