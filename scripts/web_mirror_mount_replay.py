"""Check usability of named WEB 409 node origins as jaw mount pivots."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import parse

NAMES = ("left", "right")
PINS = ("6df45411cd9848b758c650ded6eb45c8f77214b33a0d99ae67509a3b070e74ac",
        "c18dc7b544ae4338cae1352a40fcdfa459a4c6e1c77c71e7da217334266b73f3")


def assembly(blob):
    doc, _ = parse(blob)
    if doc.get("animations") or len(doc["nodes"])!=2 or {n["name"] for n in doc["nodes"]}!=set(NAMES):
        raise ValueError("Expected two named, static jaw nodes")
    scene=trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False)
    jaws={}
    for name in NAMES:
        frame, geom=scene.graph[name]
        vertices=1000*trimesh.transform_points(scene.geometry[geom].vertices,frame)
        plane = (max if name=="left" else min)(vertices[:,0])
        pad=vertices[np.abs(vertices[:,0]-plane)<.0001]
        if len(pad)<4 or np.any(np.ptp(pad,axis=0)[1:]<=0):
            raise ValueError("Undefined tip pad")
        jaws[name]=dict(origin_mm=(1000*frame[:3,3]).tolist(),pad_center_mm=((pad.max(0)+pad.min(0))/2).tolist(),
                        basis_determinant=float(np.linalg.det(frame[:3,:3])))
    return jaws


def posed(jaws, pivots, degrees):
    centers={}
    for name, sign in zip(NAMES,(1,-1),strict=True):
        angle=np.deg2rad(sign*degrees)
        c,s=np.cos(angle),np.sin(angle)
        rot=np.array([[c,0,s],[0,1,0],[-s,0,c]])
        p=np.array(pivots[name])
        centers[name]=(p+rot@(np.array(jaws[name]["pad_center_mm"])-p)).tolist()
    return dict(pad_centers_mm=centers,center_x_separation_mm=centers["right"][0]-centers["left"][0])


def compare(source,exported):
    a,b=map(assembly,(source,exported))
    p={n:a[n]["origin_mm"] for n in NAMES}
    q={n:b[n]["origin_mm"] for n in NAMES}
    baseline=posed(a,p,5)
    naive=posed(b,q,5)
    corrected=posed(b,p,5)
    def errors(x,y):
        return {n:float(np.linalg.norm(np.subtract(x[n],y[n]))) for n in NAMES}
    return dict(source_jaws=a,returned_jaws=b,origins_displaced_mm=errors(p,q),
                rest_center_difference_mm=errors(posed(a,p,0)["pad_centers_mm"],posed(b,q,0)["pad_centers_mm"]),
                signed_degrees_world_y={"left":5,"right":-5},source_pose=baseline,
                returned_node_pivot_pose=naive,returned_source_pivot_pose=corrected,
                node_pivot_error_mm=errors(baseline["pad_centers_mm"],naive["pad_centers_mm"]),
                source_pivot_error_mm=errors(baseline["pad_centers_mm"],corrected["pad_centers_mm"]))


def report(folder):
    blobs=[(folder/name).read_bytes() for name in ("mirrored.glb","mirrored.low.glb")]
    digests=tuple(hashlib.sha256(b).hexdigest() for b in blobs)
    if digests!=PINS:
        raise ValueError("Unexpected job 409 input or export")
    return dict(job=409,source_sha256=digests[0],export_sha256=digests[1],**compare(*blobs),
                scope="Counterfactual downstream pivot use on two static assets. Rotate about the same world Y "
                      "directions through each named node origin; this isolates pivot translation from basis handedness. "
                      "No authored joint, animation, physical mounting specification or service tolerance is assumed.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=Path("artifacts/beta/mirrored-jaws-001"))
    print(json.dumps(report(parser.parse_args().folder),indent=2,sort_keys=True,allow_nan=False))
