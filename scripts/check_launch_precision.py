"""Test job 400 clearance decisions against adjacent stored vertex coordinates."""
import argparse
import hashlib
from itertools import product
import json
from pathlib import Path

import numpy as np
import trimesh

from core.texture_audit import _chunks
from scripts.check_field_clearance import swept_peak
from scripts.check_field_travel import center
from scripts.check_scheduled_yaw import head_frame


def positions(blob,target):
    doc,binary = _chunks(blob)
    node, = [n for n in doc["nodes"] if n.get("name")==target]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    index = primitive["attributes"]["POSITION"]
    accessor = doc["accessors"][index]
    view = doc["bufferViews"][accessor["bufferView"]]
    if (accessor["componentType"]!=5126 or accessor["type"]!="VEC3" or "sparse" in accessor
            or view["buffer"]!=0 or view.get("byteStride",12)!=12):
        raise ValueError("Expected packed binary32 positions")
    offset = view.get("byteOffset",0)+accessor.get("byteOffset",0)
    return index,np.frombuffer(binary,dtype="<f4",count=3*accessor["count"],offset=offset).reshape(-1,3)


def study(root,data,rigid=False):
    keys = ("launch-transition","route-witness","diagonal","launch-witness")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    transition,reference,control,early = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(transition["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed transition inputs")
    path = root/"decoded.glb"
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest()!=control["sha256"][path.name]:
        raise ValueError("Changed mesh")
    index,vertices = positions(blob,reference["target"])
    origin = np.array([870000,787000,-620000])
    vertex = np.array(reference["vertex_um"])
    ids = np.flatnonzero((vertices.astype(float)*1e6-origin==vertex).all(axis=1))
    stored = vertices[ids[0]]
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    x,z = a+transition["fraction"]*(b-a)+transition["drift_um"]
    pivot = np.array([x,880,z])
    direction = vertex-[x,vertex[1],z]
    normal = direction*np.sin(np.deg2rad(2))/np.linalg.norm(direction)
    normal[1] = np.cos(np.deg2rad(2))
    first,second = transition["cases"]
    if first["command_deg"]!=second["command_deg"]:
        raise ValueError("Expected a common pose")
    frames = [head_frame(normal,first["command_deg"]+transition[k]) for k in ("resolved_deg","witness_deg")]
    scene = trimesh.load_scene(path,process=False).dump()
    triangles = np.concatenate([m.triangles for m in scene])*1e6-origin
    uv = triangles[:,:,[0,2]]
    keep = ((uv.min(axis=1)<=b+6000)&(uv.max(axis=1)>=a-6000)).all(axis=1)
    near = triangles[keep]
    mask = (near==vertex).all(axis=2)
    if not mask.any():
        raise ValueError("Vertex missing from world geometry")
    extra = {}
    if rigid:
        target, = [m for m in scene if m.metadata["name"]==reference["target"]]
        if not (np.spacing(np.abs(vertices))==2**-24).all():
            raise ValueError("Nonuniform coordinate steps")
        moving = np.concatenate([np.full(len(m.faces),m is target) for m in scene])
        if not moving[keep][mask.any(axis=1)].all():
            raise ValueError("Shared vertex outside target")
        keep |= moving
        near = triangles[keep]
        mask = moving[keep]
        extra.update(target=reference["target"],faces=len(target.faces))
    prior = early["cases"][0]
    u,v = a+prior["fraction"]*(b-a)+prior["drift_um"]
    vector = vertex-[u,vertex[1],v]
    tilt = vector*np.sin(np.deg2rad(2))/np.linalg.norm(vector)
    tilt[1] = np.cos(np.deg2rad(2))
    control_frame = head_frame(tilt,prior["yaw_deg"])
    def gaps(delta):
        trial = near.copy()
        trial[mask] += delta
        values = [float(-swept_peak((trial-pivot)@f,np.zeros(2),np.zeros(2),4000)) for f in frames]
        values.append(float(-swept_peak((trial-[u,880,v])@control_frame,np.zeros(2),np.zeros(2),4000)))
        return values
    original = gaps(np.zeros(3))
    if not np.allclose(original,[first["control_gap_um"],first["gaps_um"][path.name],prior["normal_gap_um"][path.name]],atol=1e-8,rtol=0):
        raise ValueError("Original decisions changed")
    rows = []
    for signs in product((-1,0,1),repeat=3):
        if not any(signs):
            continue
        direction = np.array(signs)
        toward = np.where(direction>0,np.inf,np.where(direction<0,-np.inf,stored))
        neighbor = np.nextafter(stored,toward.astype(np.float32))
        delta = (neighbor.astype(float)-stored)*1e6
        rows.append(dict(steps=signs,delta_nm=(1000*delta).tolist(),gaps_um=gaps(delta)))
    if rigid:
        extra["downward_um"] = [gaps(np.array([0,-i,0])*2**-24*1e6) for i in range(6)]
    return dict(**extra,inputs=hashes,accessor=index,stored_m=stored.tolist(),position_indices=ids.tolist(),
                corner_count=int(mask.sum())*(3 if rigid else 1),errors_deg=[transition["resolved_deg"],transition["witness_deg"],prior["tracking_error_deg"]],
                original_um=original,perturbations=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--rigid",action="store_true",help="Translate the whole bushing")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),parser.parse_args().rigid),
                     indent=2,allow_nan=False))
