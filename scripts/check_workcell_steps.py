"""Compare cap-to-flange step heights at fixed offsets on all job 400 bushings."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data, opposite=False, perpendicular=False, *, angle=None):
    if angle is not None and (opposite or perpendicular):
        raise ValueError("Select a single rotation")
    keys = ("rim-sites","cap-registration","flange-registration","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    sites,cap,flange,manifest = map(json.loads,raw.values())
    if any(r["inputs"][k]!=hashes[k] for r in (cap,flange) for k in ("rim-sites","diagonal")):
        raise ValueError("Changed registration inputs")
    scenes = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        scenes[name] = trimesh.load_scene(path,process=False)
    anchor, = [r for r in sites["rows"] if r["site"]==cap["site"]]
    if cap["site"]!=flange["site"] or cap["pitch_um"]!=flange["pitch_um"]:
        raise ValueError("Mismatched footprints")
    pitch = cap["pitch_um"]*1e-6
    n = 256
    grid = ((np.arange(n)+.5)/n-.5)*pitch
    rows = []
    if opposite:
        pair_key = "perpendicular-steps" if perpendicular else "steps"
        baseline_raw = (data/f"workcell-web-400-{pair_key}.json").read_bytes()
        baseline = json.loads(baseline_raw)
        if baseline["inputs"]!=hashes or baseline["n"]!=n or baseline["pitch_um"]!=sites["pitch_um"]:
            raise ValueError("Changed step inputs")
        hashes[pair_key] = hashlib.sha256(baseline_raw).hexdigest()
        original = {r["site"]:r["step_change_um"] for r in baseline["rows"]}
        if perpendicular:
            previous = (data/"workcell-web-400-opposite-steps.json").read_bytes()
            prior = json.loads(previous)
            if prior["inputs"] != dict(baseline["inputs"],steps=hashlib.sha256(
                    (data/"workcell-web-400-steps.json").read_bytes()).hexdigest()):
                raise ValueError("Changed opposing steps")
            hashes["opposite-steps"] = hashlib.sha256(previous).hexdigest()
            means = {r["site"]:r["common_um"] for r in prior["rows"]}
    for site in sites["rows"]:
        delta = np.subtract(site["source_center_xz_m"],anchor["source_center_xz_m"])
        heights = {}
        for key,ref,level in (("cap",cap,.787),("flange",flange,.753)):
            center = np.array(ref["center_xz_m"])+delta
            if angle is not None:
                theta = np.deg2rad(angle)
                c,s = np.cos(theta),np.sin(theta)
                relative = center-site["source_center_xz_m"]
                center = site["source_center_xz_m"]+np.array([[c,-s],[s,c]])@relative
            if perpendicular:
                relative = center-site["source_center_xz_m"]
                center = site["source_center_xz_m"]+np.array([-relative[1],relative[0]])
            if opposite:
                center = 2*np.array(site["source_center_xz_m"])-center
            x,z = np.meshgrid(center[0]+grid,center[1]+grid)
            heights[key] = {}
            for name,scene in scenes.items():
                items = local_parts(scene,center,pitch/2)
                image,owners = first_hits(items,1,1,x,z)
                if not np.all(owners==site["site"]):
                    raise ValueError("Unexpected surface owner")
                if name=="workcell.glb" and not np.allclose(image,level,atol=1e-7,rtol=0):
                    raise ValueError("Source is not planar at inspection point")
                value = float(np.median(image)*1000)
                if site==anchor and angle is None and not (opposite or perpendicular):
                    baseline, = [r for r in ref["rows"] if r["n"]==n and r["shift_um"]==[0,0]]
                    if abs(value-baseline["median_mm"][name])>1e-6:
                        raise ValueError("Control median changed")
                heights[key][name] = value
        shifts = {k:1000*(v["decoded.glb"]-v["workcell.glb"]) for k,v in heights.items()}
        rows.append(dict(site=site["site"],median_mm=heights,change_um=shifts,
                         step_change_um=shifts["cap"]-shifts["flange"]))
        if opposite:
            first,second = original[site["site"]],rows[-1]["step_change_um"]
            rows[-1].update(common_um=(first+second)/2,directional_um=(first-second)/2)
            if perpendicular:
                rows[-1]["plane_residual_um"] = abs(means[site["site"]]-rows[-1]["common_um"])/2
    return dict(inputs=hashes,n=n,pitch_um=cap["pitch_um"],rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--opposite",action="store_true",help="Rotate both footprints by 180 degrees and compare with the archived steps")
    parser.add_argument("--perpendicular",action="store_true",help="Turn the inspection offsets 90 degrees in XZ")
    args = parser.parse_args()
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),args.opposite,args.perpendicular),
                     indent=2,allow_nan=False))
