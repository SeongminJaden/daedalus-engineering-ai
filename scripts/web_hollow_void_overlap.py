"""Verify fixed-frame cavity occupancy change on the archived WEB 386 cuboid control."""
import argparse
import hashlib
import io
import itertools
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_hollow_block import containment_margin_mm

PINS={"source":("hollow-block.glb","e4647bc773ee6b212c438d28bff9bb13b283615eff7c176f31fa8256dcc0d701"),
      "export":("hollow-block_glb.low.glb","d41fcb8605dbf5da7a6d00ec3af4791001e7a12eb6eceb194038f7c46d1e090d")}


def box_bounds(mesh):
    """Require all six rectangular faces, including complementary face triangulations."""
    lo,hi=mesh.bounds
    if np.any(hi<=lo) or len(mesh.faces)!=12 or set(map(tuple,mesh.vertices))!=set(itertools.product(*zip(lo,hi))):
        raise ValueError("Expected the archived axis-aligned cuboid geometry")
    for axis in range(3):
        for plane in (lo[axis],hi[axis]):
            tri=mesh.triangles[(mesh.triangles[:,:,axis]==plane).all(axis=1)]
            if len(tri)!=2:
                raise ValueError("Incomplete box boundary")
            common=sorted(set(map(tuple,tri[0]))&set(map(tuple,tri[1])))
            if len(common)!=2 or np.count_nonzero(np.subtract(*common))!=2:
                raise ValueError("Face triangles must share a diagonal")
    return mesh.bounds*1000


def cavity(blob):
    mesh=trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False).to_mesh()
    vertices,inv=np.unique(mesh.vertices,axis=0,return_inverse=True)
    mesh=trimesh.Trimesh(vertices,inv.ravel()[mesh.faces],process=False)
    shells=mesh.split(only_watertight=False,repair=False)
    if len(shells)!=2 or not all(s.is_watertight and s.is_winding_consistent for s in shells):
        raise ValueError("Expected two closed oriented shells")
    if containment_margin_mm(shells)<=0:
        raise ValueError("Cavity not strictly contained")
    inner,outer=sorted(shells,key=lambda s:s.volume)
    return box_bounds(inner),box_bounds(outer)


def compare(source,export):
    a,outer_a=cavity(source)
    b,outer_b=cavity(export)
    if np.any(np.minimum(a[0],b[0])<=np.maximum(outer_a[0],outer_b[0])) or np.any(
            np.maximum(a[1],b[1])>=np.minimum(outer_a[1],outer_b[1])):
        raise ValueError("Cavity difference not interior to both outer shells")
    va,vb=(float(np.prod(x[1]-x[0])) for x in (a,b))
    both=float(np.prod(np.maximum(0,np.minimum(a[1],b[1])-np.maximum(a[0],b[0]))))
    lost,gained=va-both,vb-both
    return dict(source_bounds_mm=a.tolist(),export_bounds_mm=b.tolist(),corresponding_face_shifts_um=((b-a)*1000).tolist(),
                source_void_mm3=va,export_void_mm3=vb,common_void_mm3=both,
                void_to_material_mm3=lost,material_to_void_mm3=gained,changed_occupancy_mm3=lost+gained,
                signed_void_change_mm3=vb-va,void_iou=both/(va+vb-both))


def report(folder):
    blobs=[]
    for filename,digest in PINS.values():
        blob=(folder/filename).read_bytes()
        if hashlib.sha256(blob).hexdigest()!=digest:
            raise ValueError("Changed WEB 386 archive")
        blobs.append(blob)
    return dict(job=386,source_sha256=PINS["source"][1],export_sha256=PINS["export"][1],**compare(*blobs),
                scope="Exact box overlap in the GLBs' shared world coordinates, without realignment. "
                      "Only interior cavity occupancy is counted. No manufactured tolerance is specified.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--folder",type=Path,default=Path("artifacts/beta/hollow-block-001"))
    print(json.dumps(report(parser.parse_args().folder),indent=2,sort_keys=True,allow_nan=False))
