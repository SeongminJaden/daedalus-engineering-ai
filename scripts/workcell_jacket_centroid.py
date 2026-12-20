"""Measure projected width centers and area centroids on closed WEB 400 sections."""
from hashlib import sha256
import json

from scripts.workcell_jacket_pitch import DATA, ROOT, np, trimesh

SOURCE = "d3e9b56d87304411c13e06f9b93585235513a41d2dfdcb8246e694fd76e1396a"


def loop(segments):
    adj = {}
    for a,b in np.round(segments,8):
        u,v = tuple(a),tuple(b)
        if u==v:
            continue
        adj.setdefault(u,[]).append(v)
        adj.setdefault(v,[]).append(u)
    if len(adj)<3 or any(len(set(v))!=2 or len(v)!=2 for v in adj.values()):
        raise ValueError("Open or branching section")
    first = min(adj)
    path = [first]
    previous = None
    while True:
        u = path[-1]
        v = next(v for v in adj[u] if v!=previous)
        if v==first:
            break
        path.append(v)
        previous = u
    if len(path)!=len(adj):
        raise ValueError("Multiple loops")
    return np.array(path)


def measure(segments):
    p = loop(segments)
    offset = p.mean(axis=0)
    a = p-offset
    b = np.roll(a,-1,axis=0)
    cross = a[:,0]*b[:,1]-b[:,0]*a[:,1]
    if abs(cross.sum())<1e-12:
        raise ValueError("Degenerate section")
    centroid = offset+((a+b)*cross[:,None]).sum(axis=0)/(3*cross.sum())
    return dict(area_mm2=float(abs(cross.sum())/2),centroid_z_mm=float(centroid[1]),
                midpoint_z_mm=float((p[:,1].min()+p[:,1].max())/2))


def inspect(path,digest,x):
    if sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError("Unexpected mesh")
    meshes = {}
    for m in trimesh.load_scene(path,process=False).dump():
        name = m.metadata.get("name")
        if name in ("cable-4","cable-7"):
            if name in meshes:
                raise ValueError("Duplicate cable")
            meshes[name] = m
    rows = []
    for station in (345.,x,347.5):
        pair = [measure(trimesh.intersections.mesh_plane(meshes[name],[1,0,0],[station/1000,0,0])[:,:,1:]*1000)
                for name in ("cable-4","cable-7")]
        mid,center = [pair[0][key]-pair[1][key] for key in ("midpoint_z_mm","centroid_z_mm")]
        rows.append(dict(x_mm=station,cable_4=pair[0],cable_7=pair[1],midpoint_spacing_mm=mid,
                         centroid_spacing_mm=center,midpoint_minus_centroid_mm=mid-center))
    return dict(sha256=digest,sections=rows)


def study():
    raw = (DATA/"workcell-jacket-pitch-peak-v1.json").read_bytes()
    if sha256(raw).hexdigest()!=SOURCE:
        raise ValueError("Pitch archive changed")
    archive = json.loads(raw)
    peak = archive["export"]["with_vertices"]
    x = peak["x_mm"]
    files = ROOT/"artifacts/beta/complex-workcell-001"
    result = dict(schema="daedalus.jacket_centroid.v1",source_sha256=SOURCE,job=400,
                  source=inspect(DATA/"complex-workcell-001.glb",archive["source"]["sha256"],x),
                  export=inspect(files/"workcell_glb.low.glb",archive["export"]["sha256"],x),
                  scope="Single closed YZ sections, endpoints rounded to eight decimal places in mm. "
                        "Projected width center and uniform area centroid are geometric estimators only.")
    spacing = result["export"]["sections"][1]["midpoint_spacing_mm"]
    if abs(spacing-(peak["centers_mm"][4]-peak["centers_mm"][7]))>1e-7:
        raise ValueError("Midpoint witness changed")
    return result


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
