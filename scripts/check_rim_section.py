"""Resolve downward median crossings with transverse sections through job 400 pixels."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data):
    keys = ("rim-neighborhood","rim-depth","diagonal")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    region,depth,manifest = map(json.loads,raw.values())
    if any(region["inputs"][k]!=hashes[k] for k in keys[1:]):
        raise ValueError("Changed neighborhood inputs")
    fine = region["rows"][-1]
    cases = [r for r in fine["switches"] if r["change_mm"]<0]
    origin = np.array(depth["vertex_m"])[[0,2]]
    half = depth["pitch_um"]/2
    n = fine["n"]
    grid = ((np.arange(n)+.5)/n-.5)*2*half
    line = np.arange(-half,half+1)
    parts = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        parts[name] = local_parts(trimesh.load_scene(path,process=False),origin,
                                  (depth["radius_um"]+half)*1e-6)
    threshold = region["threshold_mm"]*.001
    rows = []
    for case in cases:
        center = origin + np.array(case["xz_um"])*1e-6
        x,z = np.meshgrid(center[0]+grid*1e-6,center[1]+grid*1e-6)
        records = {}
        for name,items in parts.items():
            section,owners = first_hits(items,1,1,np.full_like(line,center[0]),center[1]+line*1e-6)
            image,labels = first_hits(items,1,1,x,z)
            if not (np.all(owners==depth["target"]) and np.all(labels==depth["target"])):
                raise ValueError("Unexpected surface owner")
            above = section>threshold
            jumps = np.flatnonzero(above[:-1]!=above[1:])
            if len(jumps)!=1 or above[0]:
                raise ValueError("Expected one rising edge")
            j = jumps[0]
            records[name] = dict(edge_um=line[j:j+2].tolist(),center_mm=float(section[len(line)//2]*1000),
                                 upper=int((image>threshold).sum()),median_mm=float(np.median(image)*1000))
        diff = records["decoded.glb"]["median_mm"]-records["workcell.glb"]["median_mm"]
        if abs(diff-case["change_mm"])>1e-6:
            raise ValueError("Median replay changed")
        rows.append(dict(xz_um=case["xz_um"],sections=records))
    return dict(inputs=hashes,n=n,threshold_mm=region["threshold_mm"],rows=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
