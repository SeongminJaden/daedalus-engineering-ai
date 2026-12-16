"""Keep the source bore and both entry chamfers while reducing exterior rings."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_axis_budget import alignment
from scripts.measure_bushing_entry_depth import entry_bracket
from scripts.scan_step_angles import measure_steps


def selective_mesh(source,exterior,*,retain_flange=False,retain_barrel=False,retain_flange_chamfers=False):
    """Stitch consecutive rings in angular order using the original seam."""
    full = list(range(128))
    if not exterior or exterior[0]!=0 or sorted(set(exterior))!=exterior or exterior[-1]>=128:
        raise ValueError("Expected increasing meridian indices starting at zero")
    fixed = (0,2,3,9,10,11) if retain_flange else (0,9,10,11)
    if retain_barrel:
        fixed += (6,7)
    if retain_flange_chamfers:
        fixed += (1,4)
    rings = [full if i in fixed else exterior for i in range(12)]
    faces = []
    for k,first in enumerate(rings):
        other = (k+1)%12
        second = rings[other]
        a,b = first+[128],second+[128]
        i = j = 0
        while i<len(first) or j<len(second):
            left,right = 12*(a[i]%128)+k,12*(b[j]%128)+other
            if j==len(second) or (i<len(first) and a[i+1]<=b[j+1]):
                i += 1
                faces.append((left,12*(a[i]%128)+k,right))
            else:
                j += 1
                faces.append((right,left,12*(b[j]%128)+other))
    mesh = trimesh.Trimesh(source.vertices.copy(),faces,process=False)
    if retain_flange and source.visual.kind=="vertex":
        mesh.visual.vertex_colors = source.visual.vertex_colors.copy()
        mesh.metadata.update(source.metadata)
    mesh.remove_unreferenced_vertices()
    if not mesh.is_volume or mesh.euler_number!=0 or len(mesh.faces)!=2*sum(map(len,rings)):
        raise ValueError("Invalid stitched bushing")
    return mesh


def compare(data,*,roundtrip=False):
    raw = (data/"bushing-web-415-profile-entry.json").read_bytes()
    entry = json.loads(raw)
    path = data/"isolated-bushing-415-source.glb"
    def read(name,digest):
        content = (data/name).read_bytes()
        if hashlib.sha256(content).hexdigest()!=digest:
            raise ValueError("Changed bushing inputs")
        return json.loads(content)
    study = read("bushing-web-415-radius-tradeoff.json",entry["tradeoff_sha256"])
    fit = read("bushing-web-415-step-fit.json",study["fit_sha256"])
    if hashlib.sha256(path.read_bytes()).hexdigest()!=fit["source_sha256"]:
        raise ValueError("Changed source")
    source = trimesh.load_scene(path,process=False).to_mesh()
    paired = read("bushing-web-415-step-control.json",fit["paired_sha256"])
    def ref(key):
        name = "workcell-web-400-"+key
        return read(name+".json",paired["inputs"][name])
    centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in ref("rim-sites")["rows"]}
    site = paired["site"]
    rows = []
    for count in ((64,) if roundtrip else (64,93,112)):
        if count==64:
            indices = list(range(0,128,2))
        else:
            choice, = [r for r in study["rows"] if r["meridians"]==count]
            indices = sorted(set(range(128))-set(choice["omitted"]))
        mesh = selective_mesh(source,indices,retain_flange=roundtrip)
        if roundtrip:
            from scripts.check_bushing_locators import locate

            expected_colors = mesh.visual.vertex_colors.copy()
            blob = mesh.export(file_type="glb")
            mesh = trimesh.load_scene(io.BytesIO(blob),file_type="glb",process=False).to_mesh()
            if mesh.visual.kind!="vertex" or not np.array_equal(mesh.visual.vertex_colors,
                    expected_colors):
                raise ValueError("Vertex colors changed")
            if not mesh.is_volume or mesh.euler_number!=0 or len(mesh.faces)!=2304:
                raise ValueError("Invalid round-trip topology")
            angles = [i*360/256 for i in range(256)]
            located = locate(source,mesh,centers[site],study["radius_um"],angles)

        parts = {"workcell.glb":[(site,source)],"decoded.glb":[(site,mesh)]}
        changes,_ = measure_steps(parts,site,centers,ref("cap-registration"),ref("flange-registration"),
                                  .0005,256,paired["angles_deg"])
        results = []
        for case in entry["rows"]:
            if case["triangles"]!=len(source.faces):
                continue
            axis = centers[site]+np.array(case["offset_um"])*1e-6
            sign,top,bottom = (1,.790,.743) if case["side"]=="top" else (-1,-.743,-.790)
            travel = entry_bracket(mesh.triangles*[1,sign,1],axis,case["radius_um"]/1000,top,bottom,tolerance=1e-8)
            results.append(travel==case["travel_mm"])
        # Distance of each source flange vertex to the nearest retained chord.
        ring = source.vertices.reshape(128,12,3)[:,2,[0,2]]
        start = ring[indices]
        if roundtrip:
            # Identify the loaded flange by elevation and radius, independent of vertex order.
            xz = mesh.vertices[:,[0,2]]
            radius = np.linalg.norm(xz-centers[site],axis=1)
            start = xz[(mesh.vertices[:,1]==source.vertices[2,1]) & (radius>.0269)]
            if len(start)!=128:
                raise ValueError("Incomplete flange")
            x,z = (start-centers[site]).T
            start = start[np.argsort(np.arctan2(z,x))]
        edge = np.roll(start,-1,axis=0)-start
        delta = ring[:,None]-start
        t = np.clip((delta*edge).sum(axis=2)/(edge*edge).sum(axis=1),0,1)
        error = np.linalg.norm(delta-t[:,:,None]*edge,axis=2).min(axis=1)
        rows.append(dict(exterior_meridians=count,matched_paths=sum(results),paths=len(results),
                         max_flange_chord_error_um=float(error.max()*1e6),
                         max_abs_step_um=float(np.abs(changes).max()),
                         fit=alignment(mesh,centers[site],study["radius_um"])))
        if roundtrip:
            rows[-1].update(source_bytes=path.stat().st_size,baseline_bytes=len(source.export(file_type="glb")),glb_bytes=len(blob),
                            glb_sha256=hashlib.sha256(blob).hexdigest(),
                            step_changes_um=changes.tolist(),orientations=len(angles),
                            max_shift_um=located["max_shift_um"],interferences=located["interferences"],
                            min_gap_um=min(located["clearance_um"]))
    return dict(entry_sha256=hashlib.sha256(raw).hexdigest(),rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roundtrip",action="store_true",help="Replay the flange-preserving GLB after export")
    args = parser.parse_args()
    print(json.dumps(compare(Path("docs/physical_ai"),roundtrip=args.roundtrip),indent=2,allow_nan=False))
