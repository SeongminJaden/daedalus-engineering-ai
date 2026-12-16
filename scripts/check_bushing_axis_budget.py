"""Full-depth alignment limits for the job 415 source and reduced profile."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_bushing_triangle_counts import preserve_profile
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


if __name__=="__main__":
    print(json.dumps(compare(Path("docs/physical_ai")),indent=2,allow_nan=False))
