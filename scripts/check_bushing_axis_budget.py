"""Full-depth alignment limits for the job 415 source and reduced profile."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_bushing_triangle_counts import connect_meridians, preserve_profile
from scripts.select_clearance_mesh import minimum_radius


def alignment(mesh,axis,radius_um):
    triangles = (mesh.triangles[:,:,[0,2]]-axis)*1e6
    centered = minimum_radius(triangles)
    # The entire search box lies in the empty central disk. For disjoint
    # polygons a closest pair can be chosen with a vertex on either side.
    if not 64*np.sqrt(2)<centered or not centered>radius_um:
        raise ValueError("Expected an open central bore and positive initial clearance")
    corners = np.array([[-1,-1],[-1,1],[1,-1],[1,1]])
    def gap(nm):
        half = nm/1000
        vertices = np.maximum(np.abs(triangles)-half,0)
        vertex_distance = np.linalg.norm(vertices,axis=2).min()
        corner_distance = min(minimum_radius(triangles-half*c) for c in corners)
        return float(min(vertex_distance,corner_distance)-radius_um)
    low,high = 0,64000
    if gap(high)>0:
        raise ValueError("Missing interference bracket")
    while high-low>1:
        mid = (low+high)//2
        if gap(mid)>0:
            low = mid
        else:
            high = mid
    return dict(triangles=len(mesh.faces),radial_contact_um=centered-radius_um,
                square_half_width_nm=low,remaining_um=gap(low),next_nm_gap_um=gap(high),
                five_um_gap=gap(5000),six_um_gap=gap(6000))


def compare(data):
    raw = (data/"bushing-web-415-step-fit.json").read_bytes()
    fit = json.loads(raw)
    depth = (data/"bushing-web-415-full-depth.json").read_bytes()
    path = data/"isolated-bushing-415-source.glb"
    if (hashlib.sha256(path.read_bytes()).hexdigest()!=fit["source_sha256"] or
            hashlib.sha256(depth).hexdigest()!=fit["depth_sha256"]):
        raise ValueError("Changed alignment inputs")
    mesh = trimesh.load_scene(path,process=False).to_mesh()
    candidate, = [r for r in fit["comparison"] if r["mesh"]=="first_clear_profile" and r["passes"]]
    axis = json.loads(depth)["axis_xz_m"]
    radius = fit["pin_diameter_mm"]*500
    profile = alignment(preserve_profile(mesh,candidate["triangles"]),axis,radius)
    if abs(profile["radial_contact_um"]-candidate["clearance_um"])>1e-6:
        raise ValueError("Changed nominal gap")
    return dict(fit_sha256=hashlib.sha256(raw).hexdigest(),axis_xz_m=axis,pin_radius_um=radius,
                source=alignment(mesh,axis,radius),profile=profile)


def profile_search(data):
    """Shortest ordered source-meridian cycle through seam zero for a ±6 µm box."""
    from scripts.scan_step_angles import measure_steps

    baseline = compare(data)
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    axis,radius = baseline["axis_xz_m"],baseline["pin_radius_um"]
    bore = (mesh.vertices.reshape(128,12,3)[:,10,[0,2]]-axis)*1e6
    winding = np.sign(np.linalg.det(bore[:2]))
    paths = [[0]]
    for end in range(1,129):
        start = np.arange(max(0,end-63),end)
        edges = bore[end%128]-bore[start]
        normal = winding*np.column_stack((edges[:,1],-edges[:,0]))
        normal /= np.linalg.norm(normal,axis=1)[:,None]
        slack = (normal*bore[start]).sum(axis=1)-6*abs(normal).sum(axis=1)-radius
        paths.append(min((paths[j]+[end] for j in start[slack>0]),key=len))
    indices = paths[-1][:-1]
    uniform = next(n for n in range(64,129) if all(
        np.sum(a*normal)>radius+6*abs(normal).sum()
        for a,normal in facets(bore[np.arange(n)*128//n],winding)))
    part = connect_meridians(mesh,indices)
    selected = alignment(part,axis,radius)
    regular = alignment(preserve_profile(mesh,24*uniform-2),axis,radius)
    if min(selected["six_um_gap"],regular["six_um_gap"])<=0:
        raise ValueError("Full-depth verification failed")
    def ref(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())
    centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in ref("rim-sites")["rows"]}
    site = "bushing-3-0"
    changes,_ = measure_steps({"workcell.glb":[(site,mesh)],"decoded.glb":[(site,part)]},
        site,centers,ref("cap-registration"),ref("flange-registration"),.0005,256,np.arange(16)*22.5)
    return dict(fit_sha256=baseline["fit_sha256"],half_width_um=6,indices=indices,
                selected=selected,uniform=regular,step_change_um=changes.tolist())


def radius_tradeoff(data):
    """Maximize worst radial clearance for every feasible meridian count."""
    baseline = compare(data)
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    axis,radius = baseline["axis_xz_m"],baseline["pin_radius_um"]
    bore = (mesh.vertices.reshape(128,12,3)[:,10,[0,2]]-axis)*1e6
    start,end = np.triu_indices(129,1)
    valid = end-start<64
    start,end = start[valid],end[valid]
    edges = bore[end%128]-bore[start]
    normal = np.sign(np.linalg.det(bore[:2]))*np.column_stack((edges[:,1],-edges[:,0]))
    normal /= np.linalg.norm(normal,axis=1)[:,None]
    gaps = np.full((129,129),-np.inf)
    gaps[start,end] = (normal*bore[start]).sum(axis=1)-6*abs(normal).sum(axis=1)-radius
    best = np.full(129,-np.inf)
    best[0] = np.inf
    parents,rows = [],[]
    for n in range(1,129):
        scores = np.minimum(best[:,None],gaps)
        best = scores.max(axis=0)
        parents.append(scores.argmax(axis=0))
        if best[-1]<=0:
            continue
        j = 128
        indices = []
        for parent in reversed(parents):
            j = int(parent[j])
            indices.append(j)
        indices.reverse()
        part = connect_meridians(mesh,indices)
        measured = alignment(part,axis,radius)["six_um_gap"]
        if abs(measured-best[-1])>1e-6:
            raise ValueError("Full-depth and bore profile disagree")
        rows.append(dict(meridians=n,triangles=len(part.faces),contact_growth_um=measured,
                         omitted=sorted(set(range(128))-set(indices))))
    return dict(fit_sha256=baseline["fit_sha256"],half_width_um=6,radius_um=radius,rows=rows)


def facets(ring,winding):
    edges = np.roll(ring,-1,axis=0)-ring
    normals = winding*np.column_stack((edges[:,1],-edges[:,0]))
    return zip(ring,normals/np.linalg.norm(normals,axis=1)[:,None])


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile-search",action="store_true",help="Select meridians for ±6 µm alignment")
    parser.add_argument("--radius-tradeoff",action="store_true",help="Maximize pin radius allowance at each face count")
    args = parser.parse_args()
    run = radius_tradeoff if args.radius_tradeoff else profile_search if args.profile_search else compare
    print(json.dumps(run(Path("docs/physical_ai")),indent=2,allow_nan=False))
