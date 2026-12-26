"""Test flattening a rotated bushing below a nonuniformly scaled fixture."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.linalg import polar
from scipy.spatial.transform import Rotation

from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts import audit_web_scene_raster as scene
from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_bushing_instances as instances
from scripts.prepare_animated_slide import encode, parse

NAME = bank.bank.NAMES[1]
PARENT = Rotation.from_euler("x", 12, degrees=True)
CHILD = Rotation.from_euler("y", 30, degrees=True)
SCALE = np.array([1., 1., .94])


def variant(base, mode):
    if mode not in ("hierarchy", "approximate", "baked"):
        raise ValueError("Unknown transform control")
    doc, data = parse(base)
    index, = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == NAME]
    node = doc["nodes"][index]
    roots = doc["scenes"][doc["scene"]]["nodes"]
    if index not in roots or any(k in node for k in ("matrix", "rotation", "scale", "children")):
        raise ValueError("Expected a root translated leaf")
    if any(c["target"].get("node") == index for a in doc.get("animations", []) for c in a["channels"]):
        raise ValueError("Animated target")
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if set(primitive["attributes"]) != {"POSITION", "TEXCOORD_0"}:
        raise ValueError("Unsupported attributes")
    p = bank.accessor(doc, data, primitive["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
    center = (p.min(axis=0).astype(float)+p.max(axis=0))/2
    pivot = center+np.asarray(node.get("translation", [0., 0., 0.]))
    a = PARENT.as_matrix() @ np.diag(SCALE) @ CHILD.as_matrix()
    rotation, stretch = polar(a)
    approx = rotation @ np.diag(np.diag(stretch))
    if mode == "hierarchy":
        parent = len(doc["nodes"])
        node.update(translation=(-CHILD.apply(center)).tolist(), rotation=CHILD.as_quat().tolist())
        doc["nodes"].append(dict(name="synthetic-scaled-fixture", translation=pivot.tolist(),
                                 rotation=PARENT.as_quat().tolist(), scale=SCALE.tolist(), children=[index]))
        roots[roots.index(index)] = parent
    elif mode == "approximate":
        node.update(translation=(pivot-approx@center).tolist(),
                    rotation=Rotation.from_matrix(rotation).as_quat().tolist(),
                    scale=np.diag(stretch).tolist())
    else:
        # The target mesh is shared. Clone it before changing its positions.
        mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
        positions = ((p.astype(float)-center)@a.T).astype("<f4")
        data += bytes(-len(data) % 4)
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=positions.nbytes))
        data += positions.tobytes()
        accessor = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=5126, type="VEC3", count=len(positions),
                                     min=positions.min(axis=0).tolist(), max=positions.max(axis=0).tolist()))
        mesh["primitives"][0]["attributes"]["POSITION"] = accessor
        node["mesh"] = len(doc["meshes"])
        doc["meshes"].append(mesh)
        node["translation"] = pivot.tolist()
        doc["buffers"][0]["byteLength"] = len(data)
    return compact.compact(encode(doc, data)), a, approx


def audit():
    source, _ = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    base, _ = instances.instance(base)
    reference, a, approx = variant(base, "hierarchy")
    ref = scene.scene_parts(reference)
    original = scene.scene_parts(base)[NAME][0]
    pivot = (original.min(axis=0)+original.max(axis=0))/2
    rows = []
    for mode in ("approximate", "baked"):
        candidate, _, _ = variant(base, mode)
        supplied = scene.scene_parts(candidate)
        if ref.keys() != supplied.keys():
            raise ValueError("Scene roster changed")
        for name in ref:
            p, f = ref[name]
            q, g = supplied[name]
            if p.shape != q.shape or not np.array_equal(f, g):
                raise ValueError("Scene topology changed")
            error = float(np.linalg.norm(p-q, axis=1).max())
            if name != NAME and error > 1e-9:
                raise ValueError("Unrelated geometry changed")
            if name == NAME:
                radial = []
                for depth in (-.015, 0., .015):
                    origin = pivot+a@np.array([0., depth, 0.])
                    for angle in np.arange(16)*2*np.pi/16:
                        direction = a@np.array([np.cos(angle), 0., np.sin(angle)])
                        direction /= np.linalg.norm(direction)
                        x, y = first_hit(p[f], origin, direction), first_hit(q[g], origin, direction)
                        if not np.isfinite(x) or not np.isfinite(y):
                            raise ValueError("Transformed bore ray missed")
                        radial.append(abs(x-y)*1000)
                rows.append(dict(mode=mode, max_world_vertex_error_mm=error*1000,
                                 max_radial_error_mm=max(radial), radial_samples=len(radial),
                                 sha256=hashlib.sha256(candidate).hexdigest(), bytes=len(candidate)))
    return dict(schema="daedalus.web_transform_hierarchy.v1", node=NAME,
                reference_sha256=hashlib.sha256(reference).hexdigest(), reference_bytes=len(reference),
                linear_transform=a.tolist(), dropped_shear_norm=float(np.linalg.norm(a-approx)),
                rows=rows, scope="Synthetic nonuniform fixture scale and rotated bushing. "
                "Approximate flattening discards shear. Baking clones the shared target mesh. "
                "No WEB optimizer or service behavior is measured.")


def export(path):
    report = json.loads(Path("docs/physical_ai/web-transform-hierarchy-v1.json").read_text())
    source, _ = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    base, _ = instances.instance(base)
    reference, _, _ = variant(base, "hierarchy")
    if hashlib.sha256(reference).hexdigest() != report["reference_sha256"]:
        raise ValueError("Hierarchy source identity changed")
    with path.open("xb") as stream:
        stream.write(reference)
    return dict(file=str(path), bytes=len(reference), sha256=report["reference_sha256"],
                service_result=False, submitted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write one new synthetic source GLB")
    args = parser.parse_args()
    print(json.dumps(export(args.output) if args.output else audit(), indent=2, allow_nan=False))
