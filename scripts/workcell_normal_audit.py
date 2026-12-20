"""Compare interpolated export normals with triangle orientation at bushing inspection sites."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bushing_probe_tilt import bushings

ROOT=Path(__file__).resolve().parents[1]/"docs/physical_ai"
SOURCE="7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b"
EXPORT="89ed5d99dfe970c26dd88b38ea7765fd3dc024348ec39515360fcddfe9d5b7b1"


def angles(mesh,points,stored=None):
    tri=mesh.triangles
    a=tri[:,0]
    e,f=tri[:,1]-a,tri[:,2]-a
    det=e[:,0]*f[:,2]-e[:,2]*f[:,0]
    good=abs(det)>1e-18
    result=[]
    for x,z in points:
        dx,dz=x-a[:,0],z-a[:,2]
        u=np.divide(dx*f[:,2]-dz*f[:,0],det,out=np.zeros_like(det),where=good)
        v=np.divide(dz*e[:,0]-dx*e[:,2],det,out=np.zeros_like(det),where=good)
        depth=np.where(good & (u>=-1e-10) & (v>=-1e-10) & (u+v<=1+1e-10),
                       a[:,1]+u*e[:,1]+v*f[:,1],-np.inf)
        i=int(depth.argmax())
        if not np.isfinite(depth[i]) or np.sum(abs(depth-depth[i])<1e-12)!=1:
            raise ValueError("Missing or ambiguous inspection hit")
        face=mesh.face_normals[i]
        def tilt(n):
            if not np.isfinite(n).all() or np.linalg.norm(n)<1e-10:
                raise ValueError("Invalid normal")
            return float(np.degrees(np.arctan2(np.hypot(n[0],n[2]),n[1])))
        shading=None
        if stored is not None:
            weights=np.array([1-u[i]-v[i],u[i],v[i]])
            shading=tilt(weights@stored[mesh.faces[i]])
        result.append((tilt(face),shading))
    return result


def study(path):
    original=ROOT/"complex-workcell-001.glb"
    if sha256(original.read_bytes()).hexdigest()!=SOURCE or sha256(path.read_bytes()).hexdigest()!=EXPORT:
        raise ValueError("Expected archived WEB 400 pair")
    src=bushings(original)
    scene=trimesh.load_scene(path,process=False)
    rows=[]
    for name,part in sorted(src.items()):
        pose,key=scene.graph[name]
        mesh=scene.geometry[key]
        # Access the importer cache before any operation can synthesize normals.
        stored=mesh._cache.cache.get("vertex_normals")
        if stored is None or not np.array_equal(pose,np.eye(4)):
            raise ValueError("Expected decoded vertex normals in world coordinates")
        theta=2*np.pi*(np.arange(16)+.5)/16
        points=part.bounds.mean(axis=0)[[0,2]]+.015*np.column_stack([np.cos(theta),np.sin(theta)])
        source=angles(part,points)
        for j,(face,shading) in enumerate(angles(mesh,points,stored)):
            rows.append(dict(name=name,site=j,source_face_deg=source[j][0],export_face_deg=face,
                             export_interpolated_deg=shading))
    if len(rows)!=576:
        raise ValueError("Incomplete site set")
    counts={key:sum(r[key]>5 for r in rows) for key in ("source_face_deg","export_face_deg","export_interpolated_deg")}
    return dict(schema="daedalus.workcell_normal_audit.v1",source_sha256=SOURCE,export_sha256=EXPORT,
                above_five_deg=counts,only_face=sum(r["export_face_deg"]>5>=r["export_interpolated_deg"] for r in rows),
                only_interpolated=sum(r["export_interpolated_deg"]>5>=r["export_face_deg"] for r in rows),
                sites=rows,scope="Topmost isolated bushing hit. Geometric and interpolated normals, no rendered lighting or contact simulation.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export",type=Path)
    print(json.dumps(study(parser.parse_args().export),indent=2,allow_nan=False))
