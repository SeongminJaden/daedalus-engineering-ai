"""Compare a local GLB's named spool motion with the rotating-spool reference."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp
import trimesh

from scripts.audit_label_roll_motion import MAX_BYTES
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_label_roll_rotation import build, SPOOL
from scripts.prepare_web_textured_bank import accessor


def world(doc, data, name, times):
    nodes = doc["nodes"]
    matches = [i for i,n in enumerate(nodes) if n.get("name")==name]
    if len(matches)!=1:
        raise ValueError("Missing or ambiguous named spool")
    parents = {}
    for i,n in enumerate(nodes):
        for child in n.get("children",[]):
            if child in parents:
                raise ValueError("Multiple parents")
            parents[child] = i
    chain, i = [], matches[0]
    while True:
        if i in chain or not 0 <= i < len(nodes):
            raise ValueError("Invalid node hierarchy")
        chain.append(i)
        if i not in parents:
            break
        i = parents[i]
    if i not in doc["scenes"][doc.get("scene",0)]["nodes"]:
        raise ValueError("Spool outside selected scene")
    clip, = doc.get("animations", [])
    channels = {}
    for c in clip["channels"]:
        target = c["target"]
        if target.get("node") not in chain:
            continue
        key = (target["node"],target.get("path"))
        if key in channels or key[1] not in ("translation","rotation"):
            raise ValueError("Unsupported spool animation")
        sampler = clip["samplers"][c["sampler"]]
        if sampler.get("interpolation","LINEAR") != "LINEAR":
            raise ValueError("Unsupported interpolation")
        t = accessor(doc,data,sampler["input"],5126,"SCALAR",1,"<f4").ravel()
        width, kind = (3,"VEC3") if key[1]=="translation" else (4,"VEC4")
        v = accessor(doc,data,sampler["output"],5126,kind,width,"<f4")
        if len(t)<2 or len(t)!=len(v) or not np.isfinite(t).all() or not np.isfinite(v).all() or np.any(np.diff(t)<=0):
            raise ValueError("Invalid keyframes")
        q = np.clip(times,t[0],t[-1])
        if key[1]=="rotation":
            values = Slerp(t,Rotation.from_quat(v))(q).as_matrix()
        else:
            values = np.column_stack([np.interp(q,t,v[:,j]) for j in range(3)])
        channels[key] = values
    transforms = []
    for k, t in enumerate(times):
        matrix = np.eye(4)
        for i in reversed(chain):
            node = nodes[i]
            if "matrix" in node or node.get("scale",[1,1,1]) != [1,1,1]:
                raise ValueError("Unsupported spool transform")
            local = np.eye(4)
            local[:3,:3] = (channels[i,"rotation"][k] if (i,"rotation") in channels else
                              Rotation.from_quat(node.get("rotation",[0,0,0,1])).as_matrix())
            local[:3,3] = (channels[i,"translation"][k] if (i,"translation") in channels else
                            node.get("translation",[0,0,0]))
            matrix = matrix @ local
        transforms.append(matrix)
    return np.array(transforms)


def mesh_arrays(blob):
    scene = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False)
    _, key = scene.graph.get(SPOOL)
    mesh = scene.geometry[key]
    return np.asarray(mesh.vertices), np.asarray(mesh.faces)


def compare(candidate):
    if len(candidate)>MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    reference = build()
    a, ab = parse(reference)
    b, bb = parse(candidate)
    result = dict(schema="daedalus.label_roll_rotation_review.v1",
                  reference_sha256=hashlib.sha256(reference).hexdigest(),
                  candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                  service_provenance_verified=False)
    times = np.linspace(0,2,17)
    try:
        x, y = world(a,ab,SPOOL,times), world(b,bb,SPOOL,times)
    except (ValueError,KeyError,IndexError,TypeError) as exc:
        return dict(result,status="unresolved_animation",reason=str(exc))
    try:
        av, af = mesh_arrays(reference)
        bv, bf = mesh_arrays(candidate)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(result,status="unresolved_mesh_correspondence",reason=str(exc))
    if av.shape!=bv.shape or af.shape!=bf.shape or not np.array_equal(af,bf) or not np.allclose(av,bv,atol=1e-8,rtol=0):
        return dict(result,status="unresolved_mesh_correspondence")
    # Compare local vertices in world space after checking exact face correspondence.
    probe = np.column_stack((av,np.ones(len(av))))
    error = np.linalg.norm((x-y) @ probe.T,axis=1) * 1000
    return dict(result,status="compared",times_s=times.tolist(),
                max_vertex_error_mm_by_time=error.max(axis=1).tolist(),
                scope="Named spool, unchanged ordered local mesh, sampled world transforms. "
                      "No material, contact, camera visibility or service provenance claim.")


def controls():
    reference=build()
    doc,data=parse(reference)
    doc["animations"][0]["channels"].pop()
    frozen=encode(doc,data)
    return dict(schema="daedalus.label_roll_rotation_controls.v1",
                identity=compare(reference), frozen_rotation=compare(frozen), synthetic=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--candidate",type=Path)
    mode.add_argument("--controls",action="store_true")
    args=parser.parse_args()
    if args.candidate and args.candidate.stat().st_size>MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    print(json.dumps(controls() if args.controls else compare(args.candidate.read_bytes()),indent=2,allow_nan=False))
