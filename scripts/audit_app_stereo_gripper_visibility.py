"""Check stereo correspondence visibility around the synthetic gripper."""
import io
import json
from itertools import product

import numpy as np
import trimesh

from scripts import audit_app_selected_gripper as gripper
from scripts import screen_app_stereo_baselines as stereo
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_animated_slide import encode, parse

RESOLUTION = (2560, 1440)
BASELINE = .5
CENTER = np.array([0., .075, 0.])
EXTENTS = (.0385, .12, .012)


def targets():
    rows = []
    for y in (.025, .065, .105):
        for x in (-.012, 0., .012):
            rows.append(dict(face="top", point=[x, y, .006]))
        rows.append(dict(face="bottom", point=[0., y, -.006]))
        for side in (-1, 1):
            rows.append(dict(face="left" if side < 0 else "right", point=[side*.01925, y, 0.]))
    return rows


def geometry(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    meshes = []
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        meshes.append(scene.geometry[geom].copy().apply_transform(transform).triangles)
    if not meshes:
        raise ValueError("Empty gripper")
    workpiece = trimesh.creation.box(extents=EXTENTS)
    workpiece.apply_translation(CENTER)
    return np.concatenate(meshes), workpiece.triangles


def classify(point, eye, blockers, workpiece):
    ray = np.asarray(point)-eye
    distance = np.linalg.norm(ray)
    if distance <= 1e-9:
        raise ValueError("Camera at target")
    ray /= distance
    hit = first_hit(workpiece, eye, ray)
    if not np.isfinite(hit) or hit < distance-1e-6:
        return "self_occluded"
    if first_hit(blockers, eye, ray) < distance-1e-6:
        return "gripper_occluded"
    return "visible"


def audit(blob=None):
    blob = gripper.reference() if blob is None else blob
    blockers, workpiece = geometry(blob)
    cams = stereo.resized_cameras(BASELINE, RESOLUTION)
    eyes = [-np.asarray(c["R"]).T @ np.asarray(c["t"]) for c in cams]
    rows = []
    for target in targets():
        point = target["point"]
        states = [classify(point, eye, blockers, workpiece) for eye in eyes]
        rows.append(dict(**target, views=states, stereo_visible=all(s == "visible" for s in states[:2]),
                         heldout_visible=states[2] == "visible"))
    counts = {}
    for row in rows:
        group = counts.setdefault(row["face"], dict(total=0, stereo_visible=0, all_three_visible=0))
        group["total"] += 1
        group["stereo_visible"] += row["stereo_visible"]
        group["all_three_visible"] += row["stereo_visible"] and row["heldout_visible"]
    return dict(schema="daedalus.app_stereo_gripper_visibility.v1",
                gripper_sha256=gripper.choose.aperture.digest(blob), resolution=list(RESOLUTION),
                baseline_m=BASELINE, workpiece_extents_m=list(EXTENTS), counts=counts, rows=rows,
                scope="Opaque static triangle rays to synthetic workpiece surface points. "
                      "Visibility is necessary for correspondence, not a detector or APP result.")


def lifted_jaw(blob):
    doc, binary = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == "jaw-left"]
    if "matrix" not in node or any(k in node for k in ("translation", "rotation", "scale")):
        raise ValueError("Unexpected jaw transform")
    node["matrix"][14] += .02
    return encode(doc, binary)


def controls():
    source = gripper.reference()
    return dict(schema="daedalus.app_stereo_visibility_controls.v1",
                selected=audit(source), lifted_jaw=audit(lifted_jaw(source)))


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
