"""Densely sample the site with the largest four-direction step shortfall."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def fit_plane(image,grid):
    """OLS on a complete centered square grid. Return height (mm), tilt (deg), RMS (µm)."""
    if image.shape!=(len(grid),len(grid)) or not np.isfinite(image).all():
        raise ValueError("Incomplete depth grid")
    mean = image.mean()
    centered = image-mean
    norm = grid@grid
    dx = centered.mean(axis=0)@grid/norm
    dz = centered.mean(axis=1)@grid/norm
    residual = centered-dx*grid-dz*grid[:,None]
    return mean*1000,np.degrees(np.arctan(np.hypot(dx,dz))),np.sqrt(np.mean(residual**2))*1e6


def scan(root,data,*,angles=None,pitch_um=None,planes=None,density=1,site=None,cache=None):
    keys = ("step-coverage","steps","rim-sites","cap-registration","flange-registration","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    coverage,base,sites,cap,flange,manifest = map(json.loads,raw.values())
    if coverage["inputs"]["steps"]!=hashes["steps"] or base["inputs"]!={k:hashes[k] for k in keys[2:]}:
        raise ValueError("Changed scan inputs")
    subset, = [r for r in coverage["subsets"] if r["angles_deg"]==[0,90,180,270]]
    target = site or subset["worst_site"]
    centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in sites["rows"]}
    origin = centers[target]
    if pitch_um is None:
        pitch_um = base["pitch_um"]
    pitch = pitch_um*1e-6
    n = base["n"]*density
    parts = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        if cache is None:
            cache = {}
        if name not in cache:
            cache[name] = trimesh.load_scene(path,process=False)
        parts[name] = local_parts(cache[name],origin,.025)
    changes,heights = measure_steps(parts,target,centers,cap,flange,pitch,n,angles,planes)
    if angles is not None:
        return hashes,target,changes,heights
    previous = coverage["changes_um"][coverage["sites"].index(target)]
    if not np.allclose(changes[::45],previous,rtol=0,atol=1e-6):
        raise ValueError("Eight-direction replay changed")
    return dict(inputs=hashes,site=target,n=n,pitch_um=base["pitch_um"],angle_step_deg=1,
                step_change_um=changes.tolist())


def measure_steps(parts,target,centers,cap,flange,pitch,n,angles,planes=None):
    origin = centers[target]
    grid = ((np.arange(n)+.5)/n-.5)*pitch
    heights = {}
    for label,ref,level in (("cap",cap,.787),("flange",flange,.753)):
        delta = ref["center_xz_m"]-centers[ref["site"]]
        heights[label] = {}
        for name,items in parts.items():
            triangles = [(key,m.triangles,m.triangles[:,:,[0,2]]) for key,m in items]
            medians = []
            if planes is not None:
                planes[label,name] = []
            for angle in (range(360) if angles is None else angles):
                t = np.deg2rad(angle)
                c,s = np.cos(t),np.sin(t)
                center = origin + np.array([[c,-s],[s,c]])@delta
                local = []
                for key,tri,xz in triangles:
                    keep = ((xz.min(axis=1)<=center+pitch/2)&(xz.max(axis=1)>=center-pitch/2)).all(axis=1)
                    if keep.any():
                        local.append((key,trimesh.Trimesh(tri[keep].reshape(-1,3),
                                      np.arange(3*keep.sum()).reshape(-1,3),process=False)))
                x,z = np.meshgrid(center[0]+grid,center[1]+grid)
                image,owner = first_hits(local,1,1,x,z)
                if not np.all(owner==target):
                    raise ValueError("Unexpected owner")
                if name=="workcell.glb" and not np.allclose(image,level,rtol=0,atol=1e-7):
                    raise ValueError("Source plane changed")
                if planes is not None:
                    planes[label,name].append(fit_plane(image,grid))
                medians.append(float(np.median(image)*1000))
            heights[label][name] = medians
    source,decoded = (np.subtract(heights["cap"][k],heights["flange"][k])
                      for k in ("workcell.glb","decoded.glb"))
    changes = (decoded-source)*1000
    return changes,heights


def isolated_control(root,data):
    """Use the unchanged workcell sampling geometry on the isolated job 415 part."""
    keys = ["bushing-web-415-context"]+["workcell-web-400-"+k for k in
        ("rim-sites","cap-registration","flange-registration","steps","step-coverage","midpoint-screen")]
    raw = {k:(data/(k+".json")).read_bytes() for k in keys}
    context,sites,cap,flange,steps,base,mid = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if any(steps["inputs"][k]!=hashes["workcell-web-400-"+k] for k in ("rim-sites","cap-registration","flange-registration")):
        raise ValueError("Changed registration")
    target = "bushing-3-0"
    centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in sites["rows"]}
    parts = {}
    for name,key,file in (("workcell.glb","source","bushing-3-0.glb"),
                          ("decoded.glb","isolated","bushing-3-0_glb.low.glb")):
        path = root.parent/"bushing-control-001"/file
        if hashlib.sha256(path.read_bytes()).hexdigest()!=context[key]["sha256"]:
            raise ValueError("Changed isolated input")
        parts[name] = [(target,trimesh.load_scene(path,process=False).to_mesh())]
    angles = np.arange(16)*22.5
    isolated,_ = measure_steps(parts,target,centers,cap,flange,.0005,256,angles)
    actual = scan(root,data,site=target,pitch_um=500,angles=angles)[2]
    extra, = [r for r in mid["rows"] if r["site"]==target]
    expected = np.column_stack((base["changes_um"][base["sites"].index(target)],extra["midpoint_changes_um"])).ravel()
    if not np.allclose(actual,expected,atol=1e-6,rtol=0) or not np.isfinite(isolated).all():
        raise ValueError("Invalid paired measurements")
    return dict(inputs=hashes,site=target,pitch_um=500,n=256,angles_deg=angles.tolist(),
                workcell_change_um=actual.tolist(),isolated_change_um=isolated.tolist())


def refine(root,data,*,components=False,fit=False,interleave=False):
    raw = (data/"workcell-web-400-angle-scan.json").read_bytes()
    reference = json.loads(raw)
    peak = int(np.argmax(np.abs(reference["step_change_um"])))
    angles = peak + np.arange(-40,41)/20
    metadata = {}
    if interleave:
        fit = True
        selection = (data/"workcell-web-400-angle-placement.json").read_bytes()
        plan = json.loads(selection)
        original = (data/"workcell-web-400-angle-planes.json").read_bytes()
        if (plan["planes_sha256"]!=hashlib.sha256(original).hexdigest() or
                json.loads(original)["scan_sha256"]!=hashlib.sha256(raw).hexdigest()):
            raise ValueError("Changed placement inputs")
        window, = [r for r in plan["rows"] if r["radius_deg"]==.25]
        center = window["best_center_deg"]
        if center!=314.45 or plan["site"]!=reference["site"] or plan["threshold_um"]!=600:
            raise ValueError("Changed inspection plan")
        # Ten interior midpoints plus the first midpoint beyond each boundary.
        angles = (round(center*40)+np.arange(-11,12,2))/40
        metadata = dict(placement_sha256=hashlib.sha256(selection).hexdigest(),
                        center_deg=center,radius_deg=window["radius_deg"],threshold_um=plan["threshold_um"])
    rows = []
    for factor in (1,.5,2):
        pitch = reference["pitch_um"]*factor
        planes = {} if fit else None
        hashes,target,values,heights = scan(root,data,angles=angles,pitch_um=pitch,planes=planes)
        if hashes!=reference["inputs"] or target!=reference["site"]:
            raise ValueError("Changed coarse scan inputs")
        if factor==1 and not interleave:
            old = np.array(reference["step_change_um"])[angles[::20].astype(int)%360]
            if not np.allclose(values[::20],old,rtol=0,atol=1e-6):
                raise ValueError("Coarse samples changed")
        row = dict(pitch_um=pitch,step_change_um=values.tolist())
        if components:
            for label,pair in heights.items():
                change = np.subtract(pair["decoded.glb"],pair["workcell.glb"])*1000
                row[label+"_change_um"] = change.tolist()
        if fit:
            changes = {}
            for label in heights:
                source,decoded = (np.array(planes[label,name]) for name in ("workcell.glb","decoded.glb"))
                changes[label] = (decoded[:,0]-source[:,0])*1000
                row[label+"_max_tilt_deg"] = decoded[:,1].max()
                row[label+"_max_rms_um"] = decoded[:,2].max()
            row["plane_step_change_um"] = (changes["cap"]-changes["flange"]).tolist()
        rows.append(row)
    if interleave:
        planes = {}
        hashes,target,_,_ = scan(root,data,angles=angles,pitch_um=1000,planes=planes,density=2)
        if hashes!=reference["inputs"] or target!=reference["site"]:
            raise ValueError("Changed density control inputs")
        def step(name):
            return np.array(planes["cap",name])[:,0]-np.array(planes["flange",name])[:,0]
        metadata["density_control"] = dict(n=2*reference["n"],pitch_um=1000,
            plane_step_change_um=((step("decoded.glb")-step("workcell.glb"))*1000).tolist())
    return dict(scan_sha256=hashlib.sha256(raw).hexdigest(),site=reference["site"],
                n=reference["n"],angles_deg=angles.tolist(),rows=rows,**metadata)


def transfer(root,data):
    """Apply one fixed angle at every source datum, without optimizing per site."""
    raw = (data/"workcell-web-400-angle-placement.json").read_bytes()
    plan = json.loads(raw)
    original = (data/"workcell-web-400-angle-planes.json").read_bytes()
    coarse = (data/"workcell-web-400-angle-scan.json").read_bytes()
    if (plan["planes_sha256"]!=hashlib.sha256(original).hexdigest() or
            json.loads(original)["scan_sha256"]!=hashlib.sha256(coarse).hexdigest()):
        raise ValueError("Changed transfer inputs")
    window, = [r for r in plan["rows"] if r["radius_deg"]==.25]
    angle = window["best_center_deg"]
    reference = json.loads(coarse)
    coverage = json.loads((data/"workcell-web-400-step-coverage.json").read_bytes())
    rows = []
    cache = {}
    for site in coverage["sites"]:
        samples = []
        for pitch in (250,500,1000):
            planes = {}
            hashes,_,values,_ = scan(root,data,angles=[angle],pitch_um=pitch,planes=planes,site=site,cache=cache)
            if hashes!=reference["inputs"]:
                raise ValueError("Changed scan inputs")
            def step(name):
                return planes["cap",name][0][0]-planes["flange",name][0][0]
            samples.append(dict(pitch_um=pitch,median_change_um=values[0],
                                plane_change_um=(step("decoded.glb")-step("workcell.glb"))*1000))
        rows.append(dict(site=site,samples=samples))
    return dict(placement_sha256=hashlib.sha256(raw).hexdigest(),selection_site=plan["site"],
                angle_deg=angle,n=reference["n"],rows=rows)


def midpoint_screen(root,data):
    """Test the frozen five directions against eight additional azimuths."""
    raw = (data/"workcell-web-400-tray-validation.json").read_bytes()
    plan = json.loads(raw)
    old = (data/"workcell-web-400-step-coverage.json").read_bytes()
    if plan["coverage_sha256"]!=hashlib.sha256(old).hexdigest():
        raise ValueError("Changed coverage archive")
    coverage = json.loads(old)
    folds = [r for r in plan["rows"] if r["threshold_um"]==200]
    chosen = [0,45,180,270,315]
    if len(folds)!=4 or any(r["chosen_deg"]!=chosen for r in folds):
        raise ValueError("Changed inspection directions")
    indices = [coverage["angles_deg"].index(a) for a in chosen]
    angles = [a+22.5 for a in coverage["angles_deg"]]
    rows = []
    cache = {}
    for site,original in zip(coverage["sites"],coverage["changes_um"],strict=True):
        hashes,_,values,_ = scan(root,data,angles=angles,pitch_um=500,site=site,cache=cache)
        if hashes["step-coverage"]!=plan["coverage_sha256"] or not np.isfinite(values).all():
            raise ValueError("Invalid midpoint observations")
        five = min(original[i] for i in indices)
        rows.append(dict(site=site,midpoint_changes_um=values.tolist(),five_min_um=five,
                         eight_min_um=min(original),sixteen_min_um=min(min(original),float(values.min()))))
    return dict(validation_sha256=hashlib.sha256(raw).hexdigest(),chosen_deg=chosen,
                midpoint_angles_deg=angles,threshold_um=200,pitch_um=500,rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refine",action="store_true",help="Resample the strongest recorded change at three footprint widths")
    parser.add_argument("--components",action="store_true",help="Include cap and flange changes in the refined scan")
    parser.add_argument("--planes",action="store_true",help="Compare fitted planes with the refined median scan")
    parser.add_argument("--interleave",action="store_true",help="Check the fixed inspection window on unseen midpoints")
    parser.add_argument("--transfer",action="store_true",help="Apply the fixed center to all bushing sites")
    parser.add_argument("--midpoint-screen",action="store_true",help="Check fixed directions against intermediate azimuths")
    parser.add_argument("--isolated",action="store_true",help="Replay all sixteen angles on job 415")
    args = parser.parse_args()
    root = Path("artifacts/beta/complex-workcell-001")
    data = Path("docs/physical_ai")
    if args.isolated:
        report = isolated_control(root,data)
    elif args.midpoint_screen:
        report = midpoint_screen(root,data)
    elif args.transfer:
        report = transfer(root,data)
    elif args.refine or args.components or args.planes or args.interleave:
        report = refine(root,data,components=args.components,fit=args.planes,interleave=args.interleave)
    else:
        report = scan(root,data)
    print(json.dumps(report,indent=2,allow_nan=False))
