"""Compare welded rest-surface connectivity of named label-roll parts."""
import argparse
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES
from scripts.audit_workcell_topology import topology, WELD_M
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build, sha
from scripts.prepare_web_textured_bank import accessor
from scripts.prepare_workcell_label_roll import CENTER
from scripts.review_workcell_label_roll import NAMES, mesh_at


def measure(blob):
    if len(blob) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    rows = {}
    for name in NAMES:
        mesh = mesh_at(scene, name)
        if mesh is None:
            raise ValueError("Missing named part: " + name)
        rows[name] = topology(mesh)
    return rows


def compare(candidate):
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed reference")
    reference = measure(source)
    result = dict(schema="daedalus.label_roll_connectivity.v1", source_sha256=SOURCE_SHA,
                  candidate_sha256=sha(candidate), weld_grid_m=WELD_M, source=reference,
                  service_provenance_verified=False,
                  scope="Named rest-surface edge connectivity after coordinate welding. "
                        "Remeshing can change counts. This does not establish physical contact.")
    try:
        actual = measure(candidate)
        return dict(result, status="compared", candidate=actual,
                    component_increases=[n for n in NAMES if actual[n]["components"] > reference[n]["components"]],
                    boundary_increases=[n for n in NAMES if actual[n]["boundary_edges"] > reference[n]["boundary_edges"]],
                    nonmanifold_increases=[n for n in NAMES if actual[n]["nonmanifold_edges"] > reference[n]["nonmanifold_edges"]])
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result, status="unresolved", reason=str(exc))


def cut_control():
    """Remove two narrow strips from the spool to disconnect its surface."""
    doc, data = parse(build())
    node, = [n for n in doc["nodes"] if n.get("name") == NAMES[0]]
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    pos = accessor(doc, data, prim["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
    index = doc["accessors"][prim["indices"]]
    typ = index["componentType"]
    faces = accessor(doc, data, prim["indices"], typ, "SCALAR", 1, {5123:"<u2",5125:"<u4"}[typ]).reshape(-1,3)
    centers = pos[faces].mean(axis=1)
    kept = faces[np.abs(centers[:,0]-CENTER[0]) >= .003].astype("<u4").ravel()
    binary = bytearray(data)
    binary.extend(bytes(-len(binary)%4))
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0,byteOffset=len(binary),byteLength=kept.nbytes))
    binary.extend(kept.tobytes())
    prim["indices"] = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=view,componentType=5125,count=len(kept),type="SCALAR",
                                 min=[int(kept.min())],max=[int(kept.max())]))
    doc["buffers"][0]["byteLength"] = len(binary)
    return encode(doc,bytes(binary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--candidate", type=Path)
    group.add_argument("--controls", action="store_true")
    args = parser.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    out = (dict(synthetic=True, identity=compare(build()), cut=compare(cut_control()))
           if args.controls else compare(args.candidate.read_bytes()))
    print(json.dumps(out, indent=2, allow_nan=False))
