"""Compare cap-to-flange step heights at fixed offsets on all job 400 bushings."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data, opposite=False):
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
        baseline_raw = (data/"workcell-web-400-steps.json").read_bytes()
        baseline = json.loads(baseline_raw)
        if baseline["inputs"]!=hashes or baseline["n"]!=n or baseline["pitch_um"]!=sites["pitch_um"]:
            raise ValueError("Changed step inputs")
        hashes["steps"] = hashlib.sha256(baseline_raw).hexdigest()
        original = {r["site"]:r["step_change_um"] for r in baseline["rows"]}
    for site in sites["rows"]:
        delta = np.subtract(site["source_center_xz_m"],anchor["source_center_xz_m"])
        heights = {}
        for key,ref,level in (("cap",cap,.787),("flange",flange,.753)):
            center = np.array(ref["center_xz_m"])+delta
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
                if site==anchor and not opposite:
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
    return dict(inputs=hashes,n=n,pitch_um=cap["pitch_um"],rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--opposite",action="store_true",help="Rotate both footprints by 180 degrees and compare with the archived steps")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),parser.parse_args().opposite),
                     indent=2,allow_nan=False))
