"""Build a slotted rotary encoder and replay two optical channels plus a home index."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree


SLOTS = 512
SAMPLES = 32


def disk(block_first=False):
    """Extrude occupied annular cells, adding walls only on exposed boundaries."""
    n = SLOTS*8
    angles = np.arange(n)*(2*np.pi/n)
    radii = np.array([5,21,23,26,29,30])*.001
    solid = np.ones((len(radii)-1,n),dtype=bool)
    solid[1,:4] = False
    solid[3] = np.arange(n)%8 >= 4
    if block_first:
        solid[3,:4] = True
    x,z = np.outer(radii,np.cos(angles)),np.outer(radii,np.sin(angles))
    vertices = np.vstack([np.column_stack((x.ravel(),np.full(x.size,y),z.ravel())) for y in (-.00025,.00025)])
    faces = []

    def quad(a,b,c,d):
        faces.extend(((a,b,c),(a,c,d)))

    for r,i in zip(*np.where(solid)):
        j = (i+1)%n
        a,b = r*n+i,r*n+j
        c,d = b+n,a+n
        k = x.size
        quad(a,d,c,b)
        quad(a+k,b+k,c+k,d+k)
        if r==0 or not solid[r-1,i]:
            quad(a,b,b+k,a+k)
        if r==len(solid)-1 or not solid[r+1,i]:
            quad(c,d,d+k,c+k)
        if not solid[r,i-1]:
            quad(d,a,a+k,d+k)
        if not solid[r,j]:
            quad(b,c,c+k,b+k)
    mesh = trimesh.Trimesh(vertices,faces,process=False)
    mesh.remove_unreferenced_vertices()
    if not mesh.is_volume or mesh.euler_number!=-2*(SLOTS+1-int(block_first)):
        raise ValueError("Unexpected disk topology")
    return mesh


def transmission(mesh,radius_mm,samples=SAMPLES):
    """A ray is open if no triangle covers its XZ point under projection along Y."""
    angles = (np.arange(SLOTS*samples)+.5)*2*np.pi/(SLOTS*samples)
    points = radius_mm*.001*np.column_stack((np.cos(angles),np.sin(angles)))
    tri = mesh.triangles[:,:,[0,2]]
    center = tri.mean(axis=1)
    # A triangle inside a convex angular sector can only shadow that sector.
    # Long radial faces otherwise produce millions of irrelevant candidates.
    norms = np.linalg.norm(tri,axis=2)
    lengths = np.linalg.norm(center,axis=1)
    r = radius_mm*.001
    keep = (norms.max(axis=1)>=r-1e-12) & (
        (tri*center[:,None]).sum(axis=2).min(axis=1)<=r*lengths+1e-12)
    if not keep.any():
        return np.ones(len(points),dtype=bool)
    if (lengths[keep]==0).any() or (norms[keep]==0).any():
        raise ValueError("Disk must have a central bore")
    axis = center[keep]/lengths[keep,None]
    unit = tri[keep]/norms[keep,:,None]
    chord = np.linalg.norm(unit-axis[:,None],axis=2).max(axis=1)
    if (chord>=np.sqrt(2)).any():
        raise ValueError("Face spans too wide an angular sector")
    candidates = cKDTree(points).query_ball_point(axis*r,r*chord+1e-12)
    idx = np.concatenate(candidates).astype(int)
    selected = np.repeat(tri[keep],[len(v) for v in candidates],axis=0)
    p = selected-points[idx,None,:]
    cross = p[:,:,0]*np.roll(p[:,:,1],-1,axis=1)-p[:,:,1]*np.roll(p[:,:,0],-1,axis=1)
    hit = (cross>=-1e-18).all(axis=1)|(cross<=1e-18).all(axis=1)
    hit &= ((p.min(axis=1)<=1e-12) & (p.max(axis=1)>=-1e-12)).all(axis=1)
    clear = np.ones(len(points),dtype=bool)
    clear[idx[hit]] = False
    return clear


def decode(mesh,samples=SAMPLES):
    a = transmission(mesh,27.5,samples)
    b = np.roll(a,samples//4)
    home = transmission(mesh,22.,samples)
    # Positive rotation in the sampled XZ plane follows 00,10,11,01.
    phase = np.array([0,3,1,2])[2*a.astype(int)+b]
    diff = (phase-np.roll(phase,1))%4
    return dict(triangles=len(mesh.faces),samples=len(a),a_pulses=int((a&~np.roll(a,1)).sum()),
                home_pulses=int((home&~np.roll(home,1)).sum()),forward=int((diff==1).sum()),
                reverse=int((diff==3).sum()),invalid=int((diff==2).sum()),
                signed_counts=int((diff==1).sum()-(diff==3).sum()))


def inspect(path,samples=SAMPLES):
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                **decode(trimesh.load_scene(path,process=False).to_mesh(),samples))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path",type=Path)
    parser.add_argument("--create",action="store_true")
    parser.add_argument("--samples",type=int,choices=(32,128),default=SAMPLES)
    args = parser.parse_args()
    if args.create:
        payload = disk().export(file_type="glb")
        with args.path.open("xb") as stream:
            stream.write(payload)
    print(json.dumps(inspect(args.path,args.samples),indent=2))
