"""Offline triangle-count controls for the frozen revolved job 415 input."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_bushing_probe_tilt import tilt


def preserve_profile(mesh, count):
    # The frozen source stores 12 profile vertices on each of 128 meridians.
    # Each selected meridian contributes 24 faces. Collapse one bottom-ring
    # edge (two faces) to reach 814 or 2638 without changing the top face.
    sectors = (count+2)//24
    if 24*sectors-2!=count:
        raise ValueError("Unsupported profile count")
    return connect_meridians(mesh,np.arange(sectors)*128//sectors)


def connect_meridians(mesh,indices,*,collapse=True):
    sectors = len(indices)
    count = 24*sectors-2*int(collapse)
    vertices = mesh.vertices.reshape(128,12,3)[indices].reshape(-1,3)
    faces = np.vstack([((mesh.faces[:24]+12*i) % len(vertices)) for i in range(sectors)])
    if collapse:
        faces[faces == 12] = 0
    faces = faces[np.all(np.diff(np.sort(faces, axis=1), axis=1) != 0, axis=1)]
    result = trimesh.Trimesh(vertices, faces, process=False)
    result.remove_unreferenced_vertices()
    if len(result.faces) != count or not result.is_volume:
        raise ValueError("Profile reduction did not produce the requested closed solid")
    return result


def compare(source,*,steps=False,fit=False):
    import fast_simplification

    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != "6545ebe344f24aa4ec8674245e9aa051c92cdf354dd0d0783d65c48933ab528c":
        raise ValueError("Expected the frozen 128-meridian job 415 source")
    mesh = trimesh.load_scene(source, process=False).to_mesh()
    center = mesh.bounds.mean(axis=0)[[0, 2]]
    if fit:
        from scripts.select_clearance_mesh import minimum_radius
        steps = True
    if steps:
        from scripts.scan_step_angles import measure_steps

        data = Path("docs/physical_ai")
        raw = (data/"bushing-web-415-step-control.json").read_bytes()
        paired = json.loads(raw)
        target = paired["site"]
        def registration(key):
            name = "workcell-web-400-"+key
            content = (data/(name+".json")).read_bytes()
            if hashlib.sha256(content).hexdigest()!=paired["inputs"][name]:
                raise ValueError("Changed step registration")
            return json.loads(content)
        centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in registration("rim-sites")["rows"]}
        cap,flange = registration("cap-registration"),registration("flange-registration")
    if fit:
        depth_raw = (data/"bushing-web-415-full-depth.json").read_bytes()
        depth = json.loads(depth_raw)
        if depth["sha256"][source.name]!=digest:
            raise ValueError("Changed bore reference")
        def clearance(part):
            radius = minimum_radius(part.triangles[:,:,[0,2]]-depth["axis_xz_m"])
            return (radius*1000-depth["pin_diameter_mm"]/2)*1000
        def screen(label,count,gap,changes):
            error = float(np.max(np.abs(changes)))
            if not np.isfinite([gap,error]).all():
                raise ValueError("Nonfinite geometry")
            return dict(mesh=label,triangles=count,clearance_um=gap,max_abs_step_error_um=error,
                        passes=gap>0 and error<=200)
        joint = []
        for job,key in (("job_400","workcell_change_um"),("job_415","isolated_change_um")):
            row = depth["results"][job]
            joint.append(screen(job,row["triangles"],row["full_depth_fixed_radial_clearance_um"],paired[key]))
        sweep = []
        for sectors in range(34,111):
            part = preserve_profile(mesh,24*sectors-2)
            gap = clearance(part)
            sweep.append(dict(sectors=sectors,clearance_um=gap))
            if gap>0:
                break
        else:
            raise ValueError("No passing profile in range")
    rows = []
    for count in (814, 2638):
        vertices, faces = fast_simplification.simplify(mesh.vertices.copy(), mesh.faces.copy(),
                                                       target_count=count, agg=7)
        for method, part in (("profile", preserve_profile(mesh, count)),
                             ("quadric", trimesh.Trimesh(vertices, faces, process=False))):
            values = tilt(part, center)
            rows.append(dict(method=method, requested=count, actual=len(part.faces),
                             watertight=part.is_watertight, peak_deg=float(values.max()),
                             above_5_deg=int((values > 5).sum())))
            if steps:
                parts = {"workcell.glb":[(target,mesh)],"decoded.glb":[(target,part)]}
                changes,_ = measure_steps(parts,target,centers,cap,flange,paired["pitch_um"]*1e-6,
                                          paired["n"],paired["angles_deg"])
                rows[-1]["step_change_um"] = changes.tolist()
                if fit:
                    joint.append(screen(method,len(part.faces),clearance(part),changes))
    report = dict(source_sha256=digest, fast_simplification=fast_simplification.__version__, samples=rows)
    if steps:
        report.update(paired_sha256=hashlib.sha256(raw).hexdigest(),site=target,angles_deg=paired["angles_deg"])
    if fit:
        candidate = preserve_profile(mesh,24*sectors-2)
        parts = {"workcell.glb":[(target,mesh)],"decoded.glb":[(target,candidate)]}
        changes,_ = measure_steps(parts,target,centers,cap,flange,paired["pitch_um"]*1e-6,
                                  paired["n"],paired["angles_deg"])
        joint.append(screen("first_clear_profile",len(candidate.faces),gap,changes))
        report.update(depth_sha256=hashlib.sha256(depth_raw).hexdigest(),pin_diameter_mm=depth["pin_diameter_mm"],
                      max_error_um=200,profile_sweep=sweep,comparison=joint)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--steps",action="store_true",help="Replay the paired cap and flange measurements")
    parser.add_argument("--fit",action="store_true",help="Combine absolute step error and full-depth pin clearance")
    args = parser.parse_args()
    print(json.dumps(compare(args.source,steps=args.steps,fit=args.fit), indent=2, allow_nan=False))
