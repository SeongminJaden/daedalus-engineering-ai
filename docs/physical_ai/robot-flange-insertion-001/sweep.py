import hashlib, json
from pathlib import Path
import numpy as np
import trimesh

def cross(a,b):
    return a[...,0]*b[...,1]-a[...,1]*b[...,0]

def axis_distances(triangles):
    # Orthogonal projection of a surface triangle is its filled YZ triangle.
    a=triangles[:,:,1:]
    e=np.roll(a,-1,axis=1)-a
    den=(e*e).sum(axis=2)
    t=np.clip(np.divide(-(a*e).sum(axis=2),den,out=np.zeros_like(den),where=den>0),0,1)
    distance=np.linalg.norm(a+t[:,:,None]*e,axis=2).min(axis=1)
    side=cross(e,-a)
    inside=((side>0).all(axis=1)|(side<0).all(axis=1))
    distance[inside]=0
    return distance

test=np.array([[[0.,1,1],[0,-1,1],[0,0,-1]],[[0,2,1],[1,2,-1],[3,2,1]]])
assert np.allclose(axis_distances(test),[0,2])

import argparse
parser=argparse.ArgumentParser()
parser.add_argument("candidate",type=Path)
parser.add_argument("protocol",type=Path)
args=parser.parse_args()
spec=json.loads(args.protocol.read_text())
mesh=trimesh.load_scene(args.candidate).to_mesh()
if not mesh.is_watertight or not mesh.is_winding_consistent:
    raise ValueError("Candidate must be closed and consistently wound")
rows=[]
for offset in spec["offset_y_um"]:
    shifted=mesh.triangles-np.array([0,offset*1e-6,0])
    gap=(axis_distances(shifted).min()-spec["pin_radius_m"])*1e6
    rows.append(dict(offset_y_um=offset,min_gap_um=float(gap)))
print(json.dumps(dict(sha256=hashlib.sha256(args.candidate.read_bytes()).hexdigest(),rows=rows),indent=2))
