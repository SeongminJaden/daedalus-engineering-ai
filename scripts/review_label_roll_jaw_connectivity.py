"""Screen welded jaw connectivity in the high-detail label-roll motion scene."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES
from scripts.audit_workcell_topology import WELD_M
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_workcell_label_roll_motion import build, sha
from scripts.review_workcell_label_roll import mesh_at

JAW = "label-roll-jaw-right"


def components(mesh):
    vertices, faces = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    if not len(faces) or not np.isfinite(vertices).all():
        raise ValueError("Empty or nonfinite jaw")
    q, inverse = np.unique(np.rint(vertices / WELD_M).astype(np.int64), axis=0, return_inverse=True)
    f = inverse[faces]
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
    if not len(f):
        raise ValueError("No welded triangles")
    edges = np.concatenate((f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]))
    graph = coo_matrix((np.ones(len(edges), dtype=np.uint8), (edges[:,0], edges[:,1])),
                       shape=(len(q),len(q))).tocsr()
    _, labels = connected_components(graph, directed=False)
    used = np.unique(f)
    groups = []
    for label in np.unique(labels[used]):
        indices = used[labels[used] == label]
        points = q[indices]*WELD_M
        groups.append(dict(vertices=len(indices), min_x_m=float(points[:,0].min()),
                           max_x_m=float(points[:,0].max())))
    groups.sort(key=lambda r:(r["min_x_m"],r["max_x_m"]))
    gaps = [b["min_x_m"]-a["max_x_m"] for a,b in zip(groups,groups[1:])]
    return dict(components=len(groups), x_intervals=groups, adjacent_x_gaps_mm=[g*1000 for g in gaps])


def split_control(source):
    """Cut the right jaw in two, leaving a 0.5 mm open gap in the same node."""
    scene = trimesh.load_scene(io.BytesIO(source), file_type="glb", process=False)
    jaw = mesh_at(scene, JAW)
    cut = float(jaw.bounds.mean(axis=0)[0])
    triangles = []
    for side in (-1, 1):
        for triangle in jaw.triangles:
            polygon = []
            for a, b in zip(triangle, np.roll(triangle, -1, axis=0)):
                da, db = side*(a[0]-cut), side*(b[0]-cut)
                if da >= 0:
                    polygon.append(a)
                if (da < 0 < db) or (db < 0 < da):
                    polygon.append(a + (b-a)*(-da)/(db-da))
            for i in range(1, len(polygon)-1):
                triangles.append(np.array([polygon[0],polygon[i],polygon[i+1]]) + [side*.00025,0,0])
    if not triangles:
        raise ValueError("Unable to split jaw")
    vertices = np.asarray(triangles).reshape(-1,3)
    joined = trimesh.Trimesh(vertices=vertices, faces=np.arange(len(vertices)).reshape(-1,3), process=False)
    doc, data = parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == JAW]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if any(k != "POSITION" for k in primitive["attributes"]):
        raise ValueError("Unexpected jaw attributes")
    raw = bytearray(data)
    def append(array, kind, component):
        raw.extend(bytes(-len(raw)%4))
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=array.nbytes))
        idx = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=component, count=len(array), type=kind,
                                     min=np.atleast_1d(array.min(axis=0)).tolist(),
                                     max=np.atleast_1d(array.max(axis=0)).tolist()))
        raw.extend(array.tobytes())
        return idx
    primitive["attributes"]["POSITION"] = append(np.asarray(joined.vertices,dtype="<f4"),"VEC3",5126)
    primitive["indices"] = append(np.asarray(joined.faces,dtype="<u4").reshape(-1),"SCALAR",5125)
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc, bytes(raw))


def compare(candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    source, _ = build()
    def jaw(blob):
        scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
        m = mesh_at(scene, JAW)
        return components(m) if m is not None else None
    a,b = jaw(source),jaw(candidate)
    if a is None or a["components"] != 1:
        raise ValueError("Invalid source jaw")
    return dict(schema="daedalus.label_roll_jaw_connectivity.v1",source_sha256=sha(source),
                candidate_sha256=sha(candidate),weld_grid_m=WELD_M,source=a,candidate=b,
                disconnected=b["components"]>a["components"] if b else None,
                status="compared" if b else "unresolved",service_provenance_verified=False,
                scope="Welded right-jaw surface components only. Surface connectivity does not establish "
                      "solid attachment, mechanical strength or service behavior.")


def controls():
    source,_ = build()
    return dict(schema="daedalus.label_roll_jaw_connectivity_controls.v1",synthetic=True,
                identity=compare(source),split=compare(split_control(source)))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    g=p.add_mutually_exclusive_group(required=True)
    g.add_argument("--controls",action="store_true")
    g.add_argument("--candidate",type=Path)
    a=p.parse_args()
    if a.candidate and a.candidate.stat().st_size>MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    print(json.dumps(controls() if a.controls else compare(a.candidate.read_bytes()),indent=2,allow_nan=False))
