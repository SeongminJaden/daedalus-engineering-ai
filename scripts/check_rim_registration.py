"""Translate the same overhead footprint on both job 400 meshes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data, surface="rim"):
    keys = ("rim-control","rim-sites","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    control,sites,manifest = map(json.loads,raw.values())
    if control["inputs"]["sites"]!=hashes["rim-sites"] or sites["inputs"]["diagonal"]!=hashes["diagonal"]:
        raise ValueError("Changed registration inputs")
    target, = [r["site"] for r in control["rows"] if r["crossings"]==0]
    center = np.array(control["control_xz_m"])
    offset,level = {"rim":(0,None),"cap":(-.004,.787),"flange":(.004,.753)}[surface]
    center[0] += offset
    pitch = sites["pitch_um"]*1e-6
    shifts = [(0,0)]+[(u,0) for u in (-50,-25,-10,-5,-2,-1,1,2,5,10,25,50)]
    shifts += [(0,u) for u,_ in shifts[1:]]
    parts = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        parts[name] = local_parts(trimesh.load_scene(path,process=False),center,pitch/2+50e-6)
    rows = []
    for n in (256,512):
        grid = ((np.arange(n)+.5)/n-.5)*pitch
        x,z = np.meshgrid(center[0]+grid,center[1]+grid)
        for dx,dz in shifts:
            values = {}
            for name,items in parts.items():
                y,owner = first_hits(items,1,1,x+dx*1e-6,z+dz*1e-6)
                if not np.all(owner==target):
                    raise ValueError("Unexpected owner")
                values[name] = float(np.median(y)*1000)
                if level is not None and name=="workcell.glb" and not np.allclose(y,level,rtol=0,atol=1e-7):
                    raise ValueError("Interior footprint left the source plane")
                if level is None and not (dx or dz):
                    sample, = [s for s in control["samples"][name] if s["n"]==n]
                    if abs(values[name]-np.mean(sample["middle_mm"]))>1e-6:
                        raise ValueError("Reference median changed")
            rows.append(dict(n=n,shift_um=[dx,dz],median_mm=values,
                             drop_mm=values["workcell.glb"]-values["decoded.glb"]))
    return dict(inputs=hashes,site=target,center_xz_m=center.tolist(),pitch_um=sites["pitch_um"],rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--surface",choices=("rim","cap","flange"),default="rim",help="Place the sweep at the rim or 4 mm to either side")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),parser.parse_args().surface),
                     indent=2,allow_nan=False))
