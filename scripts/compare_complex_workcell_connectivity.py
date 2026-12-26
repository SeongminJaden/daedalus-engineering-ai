"""Check source connectivity and unchanged scene geometry across workcell variants."""
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_workcell_topology import topology, WELD_M
from scripts.check_complex_workcell_bore_resolution import ROOT, PINS


def surface_digest(vertices, faces):
    """Order- and winding-independent triangle fingerprint on the weld grid."""
    v, f = np.asarray(vertices,float), np.asarray(faces)
    if (v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all()
            or f.ndim!=2 or f.shape[1]!=3 or f.dtype.kind not in "iu"
            or not len(f) or f.min()<0 or f.max()>=len(v)):
        raise ValueError("Invalid triangle mesh")
    tri = np.rint(v[f]/WELD_M).astype(np.int64)
    vertex_order = np.lexsort((tri[:,:,2],tri[:,:,1],tri[:,:,0]),axis=1)
    tri = np.take_along_axis(tri,vertex_order[:,:,None],axis=1).reshape(-1,9)
    order = np.lexsort(tuple(tri[:,i] for i in range(8,-1,-1)))
    return hashlib.sha256(tri[order].astype("<i8").tobytes()).hexdigest()


def inspect(path, sha):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
        raise ValueError("Changed source")
    return inspect_blob(path.read_bytes())


def inspect_blob(blob):
    if len(blob)>256*1024*1024:
        raise ValueError("GLB exceeds local size budget")
    scene = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False)
    rows = {}
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom]
        vertices = trimesh.transform_points(mesh.vertices,transform)
        if name in rows:
            raise ValueError("Duplicate node")
        row = dict(surface_sha256=surface_digest(vertices,mesh.faces))
        if name.startswith("bushing-"):
            row["topology"] = topology(trimesh.Trimesh(vertices=vertices,faces=mesh.faces,process=False))
        rows[name] = row
    return rows


def audit():
    (a_name,a_sha),(b_name,b_sha) = PINS.items()
    a,b = inspect(ROOT/a_name,a_sha),inspect(ROOT/b_name,b_sha)
    if len(a)!=147 or a.keys()!=b.keys():
        raise ValueError("Unexpected node roster")
    bushings = [n for n in a if n.startswith("bushing-")]
    if len(bushings)!=36:
        raise ValueError("Unexpected bushing roster")
    fixed = [n for n in a if n not in bushings]
    changed_fixed = [n for n in fixed if a[n]["surface_sha256"]!=b[n]["surface_sha256"]]
    return dict(schema="daedalus.complex_workcell_connectivity.v1",
                sources={a_name:a_sha,b_name:b_sha},weld_grid_m=WELD_M,
                unchanged_static_nodes=len(fixed)-len(changed_fixed),changed_static_nodes=changed_fixed,
                bushing_topology={n:dict(source=a[n]["topology"],fine=b[n]["topology"]) for n in bushings},
                scope="Per-node welded connectivity and quantized unordered triangles in source world "
                      "coordinates. Fingerprints ignore winding and material. No WEB output or clearance is measured.")


def compare_rows(reference, candidate):
    common=reference.keys() & candidate.keys()
    return dict(missing_nodes=sorted(reference.keys()-candidate.keys()),
                added_nodes=sorted(candidate.keys()-reference.keys()),
                changed_surface_nodes=sorted(n for n in common
                                             if reference[n]["surface_sha256"]!=candidate[n]["surface_sha256"]),
                changed_bushing_topology={n:dict(source=reference[n]["topology"],candidate=candidate[n]["topology"])
                    for n in sorted(common) if "topology" in reference[n] and "topology" in candidate[n]
                    and reference[n]["topology"]!=candidate[n]["topology"]})


def compare(candidate):
    name="complex-workcell-002.glb"
    reference=inspect(ROOT/name,PINS[name])
    supplied=inspect_blob(candidate)
    return dict(schema="daedalus.complex_workcell_return.v1",source_sha256=PINS[name],
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                comparison=compare_rows(reference,supplied),
                scope="Named world-space quantized triangles and bushing connectivity only. "
                      "Remeshing changes fingerprints. No material, winding, clearance or service provenance is verified.")


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate",type=Path,nargs="?")
    args=parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else audit(),indent=2,allow_nan=False))
