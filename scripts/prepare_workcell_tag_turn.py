"""Prepare a high-detail workcell with staggered pin lifts and a rotating tag."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
import trimesh

from scripts.beta_input_index import web_sources
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build as motion_build, TIMES
from scripts.prepare_web_textured_bank import accessor
from scripts.preflight_app_label_roll_texture import measure
from scripts.project_complex_workcell_motion import project

TAG = "tag17"
ANGLE_DEG = (0, 0, 30, 60, 90)


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def build():
    source, _ = motion_build()
    doc, raw = parse(source)
    clip, = doc["animations"]
    index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == TAG]
    node = doc["nodes"][index]
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    if (index not in roots or any(index in n.get("children", []) for n in doc["nodes"])
            or any(k in node for k in ("matrix", "translation", "rotation", "scale", "children"))
            or any(c["target"]["node"] == index for c in clip["channels"])):
        raise ValueError("Expected an unanimated identity tag root")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    transform, geometry = scene.graph[TAG]
    if not np.allclose(transform, np.eye(4), atol=1e-12, rtol=0):
        raise ValueError("Unexpected tag transform")
    mesh = scene.geometry[geometry]
    center = np.asarray(mesh.bounds).mean(axis=0)
    if len(mesh.faces) != 2 or abs(mesh.bounds[1, 1] - mesh.bounds[0, 1]) > 1e-8:
        raise ValueError("Expected a planar tag")
    parent = len(doc["nodes"])
    node["translation"] = (-center).tolist()
    doc["nodes"].append(dict(name=TAG+"-pivot", translation=center.tolist(), children=[index]))
    roots[roots.index(index)] = parent
    angles = np.deg2rad(ANGLE_DEG)
    quats = Rotation.from_rotvec(np.column_stack((np.zeros_like(angles), angles, np.zeros_like(angles)))).as_quat().astype("<f4")
    raw += bytes(-len(raw) % 4)
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=quats.nbytes))
    output = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(quats), type="VEC4"))
    clocks = {s["input"] for s in clip["samplers"]}
    if len(clocks) != 1:
        raise ValueError("Expected shared clock")
    clip["channels"].append(dict(sampler=len(clip["samplers"]), target=dict(node=parent, path="rotation")))
    clip["samplers"].append(dict(input=clocks.pop(), output=output, interpolation="LINEAR"))
    clip["name"] = "staggered-pin-lifts-and-tag-turn"
    raw += quats.tobytes()
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc, raw)


def report(candidate):
    source, _ = motion_build()
    old, old_raw = parse(source)
    doc, raw = parse(candidate)
    if any(doc[k] != old[k] for k in ("meshes", "materials", "textures", "images")) or not raw.startswith(old_raw):
        raise ValueError("Changed source geometry or texture")
    clip, = doc["animations"]
    previous, = old["animations"]
    if clip["channels"][:-1] != previous["channels"] or clip["samplers"][:-1] != previous["samplers"]:
        raise ValueError("Changed pin motion")
    channel = clip["channels"][-1]
    sampler = clip["samplers"][channel["sampler"]]
    pivot = doc["nodes"][channel["target"]["node"]]
    child = doc["nodes"][pivot["children"][0]]
    if channel["target"]["path"] != "rotation" or sampler["interpolation"] != "LINEAR" or child["name"] != TAG:
        raise ValueError("Changed tag channel")
    quats = accessor(doc, raw, sampler["output"], 5126, "VEC4", 4, "<f4")
    times = accessor(doc, raw, sampler["input"], 5126, "SCALAR", 1, "<f4").ravel()
    if not np.allclose(np.linalg.norm(quats, axis=1), 1, atol=1e-6, rtol=0):
        raise ValueError("Invalid rotation quaternion")
    expected = Rotation.from_rotvec(np.column_stack((np.zeros(len(times)), np.deg2rad(ANGLE_DEG), np.zeros(len(times)))))
    rotations = Rotation.from_quat(quats)
    if not np.array_equal(times, TIMES) or not np.allclose(rotations.as_matrix(), expected.as_matrix(), atol=1e-6, rtol=0):
        raise ValueError("Changed tag clock or angle")
    center = np.asarray(pivot["translation"])
    if not np.allclose(center + child["translation"], 0, atol=1e-12, rtol=0):
        raise ValueError("Changed rest pivot")
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    transform, geom = scene.graph[TAG]
    if not np.allclose(transform, np.eye(4), atol=1e-12, rtol=0):
        raise ValueError("Changed source transform")
    source_node, = [n for n in old["nodes"] if n.get("name") == TAG]
    if (child.get("mesh") != source_node.get("mesh") or
            not np.allclose(center, scene.geometry[geom].bounds.mean(axis=0), atol=1e-12, rtol=0)):
        raise ValueError("Changed tag mesh or pivot")
    vertices = np.asarray(scene.geometry[geom].vertices)
    relative = vertices - center
    motion = [float(np.max(np.linalg.norm(rot.apply(relative) - relative, axis=1))) for rot in rotations]
    # Project a texture landmark under the same fixed camera in both controls.
    mesh = scene.geometry[geom]
    uv = np.asarray(mesh.visual.uv)
    if uv.shape != (len(vertices), 2):
        raise ValueError("Missing tag UV coordinates")
    target_uv = np.array([.23, .37])
    points = []
    for face in mesh.faces:
        a_uv, b_uv, c_uv = uv[face]
        matrix = np.column_stack((b_uv-a_uv, c_uv-a_uv))
        if abs(np.linalg.det(matrix)) < 1e-12:
            continue
        u, v = np.linalg.solve(matrix, target_uv-a_uv)
        if min(u, v, 1-u-v) >= -1e-8:
            points.append((1-u-v)*vertices[face[0]] + u*vertices[face[1]] + v*vertices[face[2]])
    if len(points) != 1:
        raise ValueError("Ambiguous tag landmark")
    landmark = points[0]
    moved = rotations.apply(np.broadcast_to(landmark-center, (len(times), 3))) + center
    fixed = np.broadcast_to(landmark, moved.shape)
    camera = dict(eye=(center+[0,.6,0]).tolist(), target=center.tolist(), up=[0,0,-1],
                  width=1280, height=720, vfov_deg=50)
    moved_px, _ = project(moved, **camera)
    fixed_px, _ = project(fixed, **camera)
    displacement_px = np.linalg.norm(moved_px-fixed_px, axis=1).tolist()
    image = np.asarray(mesh.visual.material.baseColorTexture.convert("RGB"))
    if image.shape[0] != image.shape[1]:
        raise ValueError("Expected square tag texture")
    changed_pixels = int(np.any(image != np.rot90(image), axis=2).sum())
    if not 0 < changed_pixels < image.shape[0]*image.shape[1]:
        raise ValueError("Tag texture lacks a useful quarter-turn control")
    a, b = measure(source), measure(candidate)
    history = web_sources()
    digest = sha(candidate)
    if a["payload"] != b["payload"]:
        raise ValueError("Changed packed payload")
    return dict(schema="daedalus.workcell_tag_turn.v1", source_sha256=sha(source), candidate_sha256=sha(candidate),
                source_bytes=len(source), candidate_bytes=len(candidate), times_s=times.tolist(),
                tag=TAG, pivot_m=center.tolist(), angles_deg=list(ANGLE_DEG),
                maximum_tag_vertex_displacement_m=motion,
                source_triangles=a["limits"]["triangles"], packed_payload_bytes=a["payload"],
                camera=camera, landmark_uv=target_uv.tolist(), projected_landmark_shift_px=displacement_px,
                texture_quarter_turn=dict(width=image.shape[1], height=image.shape[0],
                                          changed_pixels=changed_pixels),
                archived_exact_matches=sorted(k for k,v in history.items() if v == digest),
                indexed_inputs=len(history), live_novelty_verified=False,
                scope="Synthetic rigid tag motion with unchanged high-detail geometry and texture. "
                      "Vertex displacement is not visibility, detection, collision or service evidence.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    blob = build()
    result = report(blob)
    if args.output:
        with args.output.open("xb") as f:
            f.write(blob)
    print(json.dumps(result, indent=2, allow_nan=False))
