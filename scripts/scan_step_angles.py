"""Densely sample the site with the largest four-direction step shortfall."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def scan(root,data,*,angles=None,pitch_um=None):
    keys = ("step-coverage","steps","rim-sites","cap-registration","flange-registration","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    coverage,base,sites,cap,flange,manifest = map(json.loads,raw.values())
    if coverage["inputs"]["steps"]!=hashes["steps"] or base["inputs"]!={k:hashes[k] for k in keys[2:]}:
        raise ValueError("Changed scan inputs")
    subset, = [r for r in coverage["subsets"] if r["angles_deg"]==[0,90,180,270]]
    target = subset["worst_site"]
    centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in sites["rows"]}
    origin = centers[target]
    if pitch_um is None:
        pitch_um = base["pitch_um"]
    pitch = pitch_um*1e-6
    n = base["n"]
    parts = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        parts[name] = local_parts(trimesh.load_scene(path,process=False),origin,.025)
    grid = ((np.arange(n)+.5)/n-.5)*pitch
    heights = {}
    for label,ref,level in (("cap",cap,.787),("flange",flange,.753)):
        delta = ref["center_xz_m"]-centers[ref["site"]]
        heights[label] = {}
        for name,items in parts.items():
            triangles = [(key,m.triangles,m.triangles[:,:,[0,2]]) for key,m in items]
            medians = []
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
                medians.append(float(np.median(image)*1000))
            heights[label][name] = medians
    source,decoded = (np.subtract(heights["cap"][k],heights["flange"][k])
                      for k in ("workcell.glb","decoded.glb"))
    changes = (decoded-source)*1000
    if angles is not None:
        return hashes,target,changes,heights
    previous = coverage["changes_um"][coverage["sites"].index(target)]
    if not np.allclose(changes[::45],previous,rtol=0,atol=1e-6):
        raise ValueError("Eight-direction replay changed")
    return dict(inputs=hashes,site=target,n=n,pitch_um=base["pitch_um"],angle_step_deg=1,
                step_change_um=changes.tolist())


def refine(root,data,*,components=False):
    raw = (data/"workcell-web-400-angle-scan.json").read_bytes()
    reference = json.loads(raw)
    peak = int(np.argmax(np.abs(reference["step_change_um"])))
    angles = peak + np.arange(-40,41)/20
    rows = []
    for factor in (1,.5,2):
        pitch = reference["pitch_um"]*factor
        hashes,target,values,heights = scan(root,data,angles=angles,pitch_um=pitch)
        if hashes!=reference["inputs"] or target!=reference["site"]:
            raise ValueError("Changed coarse scan inputs")
        if factor==1:
            old = np.array(reference["step_change_um"])[angles[::20].astype(int)%360]
            if not np.allclose(values[::20],old,rtol=0,atol=1e-6):
                raise ValueError("Coarse samples changed")
        row = dict(pitch_um=pitch,step_change_um=values.tolist())
        if components:
            for label,pair in heights.items():
                change = np.subtract(pair["decoded.glb"],pair["workcell.glb"])*1000
                row[label+"_change_um"] = change.tolist()
        rows.append(row)
    return dict(scan_sha256=hashlib.sha256(raw).hexdigest(),site=reference["site"],
                n=reference["n"],angles_deg=angles.tolist(),rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--refine",action="store_true",help="Resample the strongest recorded change at three footprint widths")
    parser.add_argument("--components",action="store_true",help="Include cap and flange changes in the refined scan")
    args = parser.parse_args()
    run = refine if args.refine or args.components else scan
    print(json.dumps(run(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),
                         **({"components":True} if args.components else {})),
                     indent=2,allow_nan=False))
