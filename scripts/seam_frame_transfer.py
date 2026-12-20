"""Separate rigid frame inversion from binary32 GLB rounding on the seam controls."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.seam_world_reference import ROOT, PARENT, PIN, assess, checked, load_bundle

WORLD = "310adcded7cdf05ed45432c6cae496df61bbb22db448913a972da1ea97f1c298"


def variants(mesh, rotation, translation):
    local = mesh.vertices @ rotation.T + translation
    moved = trimesh.Trimesh(local, mesh.faces, process=False)
    blob = moved.export(file_type="glb", include_normals=False)
    decoded = trimesh.load_mesh(BytesIO(blob), file_type="glb", process=False)
    if not (np.array_equal(decoded.faces, mesh.faces) and
            np.array_equal(decoded.vertices, local.astype(np.float32))):
        raise ValueError("Unexpected GLB conversion")
    result = {"missing_inverse": decoded}
    errors = {}
    for name, vertices in (("inverse64", local), ("inverse_glb", decoded.vertices)):
        restored = (vertices-translation) @ rotation
        errors[name] = float(np.linalg.norm(restored-mesh.vertices, axis=1).max())
        result[name] = trimesh.Trimesh(restored, mesh.faces, process=False)
    return result, dict(sha256=sha256(blob).hexdigest(), max_error_m=errors)


def study(directory):
    world = json.loads(checked(ROOT / "workcell-seam-world-reference-v1.json", WORLD))
    poses = json.loads(checked(ROOT / "workcell-seam-foreground-v1.json", PARENT))
    if world["parent_sha256"] != PARENT or poses["manifest_sha256"] != PIN:
        raise ValueError("Unexpected reference lineage")
    centers = {p["view"]: p["center_xz_m"] for p in poses["poses"]}
    spec, meshes = load_bundle(directory)
    angle = np.deg2rad(30.)
    c, s = np.cos(angle), np.sin(angle)
    rotation = np.array([[c,0,s], [0,1,0], [-s,0,c]])
    cases = []
    for distance in (.25, 8., 64.):
        translation = np.array([distance, distance, -distance])
        files, rows = {}, []
        for view in spec["views"]:
            references = {}
            for case in view["cases"]:
                name = case["file"]
                group, record = variants(meshes[name], rotation, translation)
                if files.setdefault(name, record) != record:
                    raise ValueError("Frame serialization changed across views")
                for mode, mesh in group.items():
                    coverage, image = assess(mesh, spec, view, centers[view["view_id"]])
                    baseline, base_coverage = references.setdefault(mode, (image, coverage))
                    valid = min(coverage, base_coverage) == 1.
                    peak = float(abs(image-baseline).max())
                    if mode == "inverse64" and (not valid or peak != case["sampled_fraction"]):
                        raise ValueError("Rigid inversion changed a control")
                    rows.append(dict(view=view["view_id"], file=name, mode=mode,
                                     valid=valid, expected=case["detected"], peak=peak,
                                     detected=peak >= spec["minimum_change"] if valid else None))
        planes = np.array([v["plane_y_m"] for v in spec["views"]])
        residual = (planes + distance).astype(np.float32).astype(float) - distance - planes
        cases.append(dict(translation_m=translation.tolist(), max_plane_error_m=float(abs(residual).max()),
                          files=files, results=rows))
    return dict(schema="daedalus.seam_frame_transfer.v1", world_sha256=WORLD,
                rotation=rotation.tolist(), cases=cases)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
