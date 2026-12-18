"""Track upward-facing mating surfaces through a virtual workbench disassembly."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import numpy as np
import trimesh

from scripts.prepare_app_workcell import box

DOCS = Path(__file__).resolve().parents[1]/"docs/physical_ai"
LEGS = {f"leg-{i}-{j}": (x, z) for i, x in enumerate((-.03, 1.19))
        for j, z in enumerate((.07, -.79))}
DROP = .100


def audit(scene):
    """Move leg nodes only. Count cap triangles by resulting elevation in each footprint."""
    nodes = scene.graph.nodes_geometry
    if not LEGS.keys() <= set(nodes):
        raise ValueError("Named support missing")
    rows = {name:dict(moved_mm2=0., stationary_mm2=0., faces=[]) for name in LEGS}
    for name in sorted(nodes):
        pose, key = scene.graph[name]
        mesh = scene.geometry[key].copy().apply_transform(pose)
        moving = name in LEGS
        if moving:
            mesh.apply_translation([0, -DROP, 0])
        height = .705 - (DROP if moving else 0.)
        cap = (abs(mesh.triangles[:, :, 1]-height).max(axis=1) <= .00001) & (mesh.face_normals[:, 1] > .99999)
        for i in np.flatnonzero(cap):
            xy = mesh.triangles[i][:, [0, 2]]
            for leg, center in LEGS.items():
                if np.max(abs(xy-center)) > .03005:
                    continue
                area = float(mesh.area_faces[i]*1e6)
                row = rows[leg]
                row["moved_mm2" if moving else "stationary_mm2"] += area
                row["faces"].append(dict(owner=name, area_mm2=round(area, 5),
                                         center_mm=(mesh.triangles_center[i]*1000).round(5).tolist()))
    for row in rows.values():
        total = row["moved_mm2"]+row["stationary_mm2"]
        row["moved_fraction"] = round(row["moved_mm2"]/total, 8) if total else None
        for key in ("moved_mm2", "stationary_mm2"):
            row[key] = round(row[key], 5)
        row["faces"].sort(key=lambda f: f["center_mm"])
    return rows


def control(reassign=False):
    """Offline five-part reference, optionally moving a cap to the bench primitive."""
    scene = trimesh.Scene()
    bench = box([1.32, .035, .96], [.58, .7225, -.36])
    for name, (x, z) in LEGS.items():
        part = box([.06, .705, .06], [x, .3525, z])
        if reassign and name == "leg-1-1":
            mask = part.face_normals[:, 1] > .99
            bench = trimesh.util.concatenate([bench, part.submesh([mask], append=True, repair=False)])
            part.update_faces(~mask)
        scene.add_geometry(part, node_name=name, geom_name=name)
    scene.add_geometry(bench, node_name="bench", geom_name="bench")
    return scene.export(file_type="glb")


def package(path):
    with ZipFile(path, "x") as archive:
        for name in ("intact", "reassigned"):
            archive.writestr(ZipInfo(f"{name}.glb"), control(name=="reassigned"))


def study(root):
    reference = json.loads((DOCS/"workcell-web-400.json").read_text())["geometry"]
    result = {}
    for stage, file in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb"),
                        ("offline_intact", None), ("offline_reassigned", None)):
        blob = (root/file).read_bytes() if file else control(stage=="offline_reassigned")
        digest = sha256(blob).hexdigest()
        if file and digest != reference[stage]["sha256"]:
            raise ValueError("Unexpected archived workcell")
        scene = trimesh.load_scene(BytesIO(blob), file_type="glb", process=False, merge_primitives=True)
        result[stage] = dict(sha256=digest, legs=audit(scene))
    return dict(schema="daedalus.leg_caps.v1", drop_mm=DROP*1000, cases=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--controls", type=Path)
    args = parser.parse_args()
    if args.controls:
        package(args.controls)
    print(json.dumps(study(args.root), indent=2, sort_keys=True, allow_nan=False))
