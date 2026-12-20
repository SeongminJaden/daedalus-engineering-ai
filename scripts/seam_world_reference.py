"""Replay a fixed world-space reference after face permutation and local subdivision."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.replay_seam_bundle import PIN, ROOT, checked, foreground, load_bundle, samples

PARENT = "94bedd06dba7349ae95a5759fc47abbd3dcd80818ee44071a7633030d3cefbde"


def transform(mesh, center, plane, kind):
    vertices, faces = mesh.vertices, mesh.faces
    if kind == "split":
        # Split the patch using spatial lookup. The verifier never receives a face index.
        point = np.array([center[0], plane, center[1]])
        distance = np.linalg.norm(mesh.triangles_center-point, axis=1)
        index = int(distance.argmin())
        if distance[index] > 1e-10:
            raise ValueError("Unexpected source centroid")
        a, b, c = faces[index]
        n = len(vertices)
        faces = np.vstack((np.delete(faces, index, axis=0), [[a,b,n], [b,c,n], [c,a,n]]))
        vertices = np.vstack((vertices, point))
    elif kind == "occluded":
        n = len(vertices)
        plate = [[center[0]+x, plane-50e-6, center[1]+z] for x in (-50e-6,50e-6) for z in (-50e-6,50e-6)]
        vertices = np.vstack((vertices, plate))
        faces = np.vstack((faces, [[n,n+2,n+1], [n+1,n+2,n+3]]))
    elif kind != "reversed":
        raise ValueError("Unknown control")
    variant = trimesh.Trimesh(vertices, faces[::-1], process=False)
    blob = variant.export(file_type="glb", include_normals=False)
    return sha256(blob).hexdigest(), trimesh.load_mesh(BytesIO(blob), file_type="glb", process=False)


def assess(mesh, spec, view, center):
    rays = samples(spec, dict(view, camera_center_xz_m=center))
    plane, tolerance = view["plane_y_m"], spec["near_depth_um"]*1e-6
    coverage = float(foreground(mesh, rays, plane, tolerance).min())
    image = foreground(mesh, samples(spec, view), plane, tolerance)
    return coverage, image


def study(directory):
    parent = json.loads(checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    spec, meshes = load_bundle(directory)
    if parent["manifest_sha256"] != PIN:
        raise ValueError("Changed controls")
    centers = {p["view"]: p["center_xz_m"] for p in parent["poses"]}
    rows, files = [], {}
    for view in spec["views"]:
        center = centers[view["view_id"]]
        for kind in ("reversed", "split", "occluded"):
            images = []
            for case in view["cases"]:
                name = case["file"]
                digest, mesh = transform(meshes[name], center, view["plane_y_m"], kind)
                key = f"{kind}/{name}"
                if files.setdefault(key, digest) != digest:
                    raise ValueError("Inconsistent serialized geometry")
                coverage, image = assess(mesh, spec, view, center)
                images.append(image)
                peak = float(abs(image-images[0]).max())
                if peak != case["sampled_fraction"]:
                    raise ValueError("Control changed seam coverage")
                rows.append(dict(view=view["view_id"], control=key, reference_min=coverage,
                                 raw_peak=peak, detected=peak >= spec["minimum_change"] if coverage == 1 else None))
    return dict(schema="daedalus.seam_world_reference.v1", parent_sha256=PARENT, files=files, results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
