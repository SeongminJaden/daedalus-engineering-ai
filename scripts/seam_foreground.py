"""Check a separate coplanar patch before interpreting a paired seam signal."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.replay_seam_bundle import PIN, ROOT, checked, foreground, load_bundle, samples

REGISTRATION = "51508e64ed9b8afcbbeab93062449a780ba7a77d3de34972dab9fb5a8f9ec3ae"


def witness(meshes, view):
    """Nearest unchanged coplanar triangle centroid outside the modified face."""
    reference = meshes[0].triangles
    same = (reference[:, :, 1] == view["plane_y_m"]).all(axis=1)
    for mesh in meshes[1:]:
        same &= (mesh.triangles == reference).all(axis=(1, 2))
    same[0] = False
    indices = np.flatnonzero(same)
    if not len(indices):
        raise ValueError("No separate coplanar triangle")
    centers = reference[indices].mean(axis=1)[:, [0, 2]]
    index = np.argmin(np.linalg.norm(centers-view["camera_center_xz_m"], axis=1))
    return int(indices[index]), centers[index]


def study(directory):
    prior = json.loads(checked(ROOT / "workcell-seam-registration-v1.json", REGISTRATION))
    if prior["manifest_sha256"] != PIN:
        raise ValueError("Expected frozen poses")
    spec, meshes = load_bundle(directory)
    tolerance = spec["near_depth_um"] * 1e-6
    poses, rows = [], []
    for view in spec["views"]:
        group = [meshes[c["file"]] for c in view["cases"]]
        face, center = witness(group, view)
        poses.append(dict(view=view["view_id"], reference_face=face, center_xz_m=center.tolist()))
        rays = samples(spec, dict(view, camera_center_xz_m=center))
        for row in prior["results"]:
            if row["view"] != view["view_id"]:
                continue
            axis = row["axis"]
            shift = row["offset_um"] * 1e-6
            coords = rays + [shift if axis == "x" else 0, shift if axis == "z" else 0]
            plane = view["plane_y_m"] + (shift if axis == "depth" else 0)
            minimum = min(float(foreground(m, coords, plane, tolerance).min()) for m in group)
            valid = minimum == 1.
            rows.append(dict(view=view["view_id"], axis=axis, offset_um=row["offset_um"],
                             min_coverage=minimum, valid=valid,
                             detected=row["paired_peak"] >= spec["minimum_change"] if valid else None))
    return dict(schema="daedalus.seam_foreground.v1", registration_sha256=REGISTRATION,
                manifest_sha256=PIN, poses=poses, results=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    print(json.dumps(study(parser.parse_args().directory), indent=2, sort_keys=True, allow_nan=False))
