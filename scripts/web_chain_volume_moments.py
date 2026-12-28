"""Compare enclosed link volumes, centroids and centroidal polar moments for WEB 613."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scripts.prepare_interlocked_chain import shells

SOURCE = ("docs/physical_ai/interlocked-chain-001.glb","c2ac25ac5caf907f586ac55e5b1e5555a5f62c22ed01333b5968e2d2e95f878f")
EXPORT = ("artifacts/beta/interlocked-chain-001/interlocked-chain-001.low.glb","0f502efba71372de3ddeb0b7d55ee90c60ffa78ec738bfa787a3c0aa89ee1f8b")


def moments(mesh, axis):
    if not mesh.is_volume or axis not in (0,1,2):
        raise ValueError("Expected a closed consistently oriented positive-volume mesh and coordinate axis")
    origin = mesh.bounds.mean(axis=0)
    triangles = (mesh.triangles-origin)*1000
    a,b,c = triangles.transpose(1,0,2)
    tetra = np.einsum("ij,ij->i", a, np.cross(b,c))/6
    volume = tetra.sum()
    sums = a+b+c
    centroid = np.sum(tetra[:,None]*sums,axis=0)/(4*volume)
    # Diagonal second moments of each oriented origin-based tetrahedron.
    second = np.sum(tetra[:,None]*(sums*sums+a*a+b*b+c*c),axis=0)/20
    central = second-volume*centroid*centroid
    polar = np.delete(central,axis).sum()
    center_mm = centroid+1000*origin
    if (not np.isclose(mesh.volume*1e9,volume,rtol=1e-9,atol=1e-8)
            or not np.allclose(mesh.center_mass*1000,center_mm,rtol=0,atol=1e-8)
            or not np.isclose(mesh.moment_inertia[axis,axis]*1e15,polar,rtol=1e-8)):
        raise ValueError("Boundary integration disagrees with tetrahedral moments")
    return dict(volume_mm3=float(volume),centroid_mm=center_mm.tolist(),polar_volume_moment_mm5=float(polar),
                squared_radius_of_gyration_mm2=float(polar/volume))


def report(source=Path(SOURCE[0]), exported=Path(EXPORT[0])):
    inventories=[]
    for path,pin in ((source,SOURCE),(exported,EXPORT)):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=pin[1]:
            raise ValueError("Mesh digest mismatch")
        rings=shells(path)
        if len(rings)!=12 or any(r.euler_number!=0 for r in rings):
            raise ValueError("Changed ring topology or count")
        inventories.append([moments(r,1 if i%2 else 2) for i,r in enumerate(rings)])
    rows=[]
    for i,(a,b) in enumerate(zip(*inventories,strict=True)):
        target=np.array([25.6*i,0,0])
        if any(np.linalg.norm(np.array(x["centroid_mm"])-target)>.1 for x in (a,b)):
            raise ValueError("Unmatched ring identity")
        rows.append(dict(ring=i,normal_axis="Y" if i%2 else "Z",source=a,export=b,
                    centroid_shift_um=float(np.linalg.norm(np.subtract(b["centroid_mm"],a["centroid_mm"]))*1000),
                    volume_change_pct=100*(b["volume_mm3"]/a["volume_mm3"]-1),
                    polar_moment_change_pct=100*(b["polar_volume_moment_mm5"]/a["polar_volume_moment_mm5"]-1),
                    squared_gyration_change_pct=100*(b["squared_radius_of_gyration_mm2"]/a["squared_radius_of_gyration_mm2"]-1)))
    v0,v1=[sum(s["volume_mm3"] for s in side) for side in inventories]
    return dict(schema="web.chain-volume-moments.v1",job=613,source_sha256=SOURCE[1],export_sha256=EXPORT[1],rings=rows,
                source_volume_mm3=v0,export_volume_mm3=v1,total_volume_change_pct=100*(v1/v0-1),
                scope="Enclosed properties of the two triangulated surfaces. Rotational mass inertia would scale "
                      "with an assumed uniform density. No material measurement, dynamics or service tolerance supplied.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--export",type=Path,default=Path(EXPORT[0]))
    print(json.dumps(report(exported=parser.parse_args().export),sort_keys=True,indent=2,allow_nan=False))
