"""Count depth-layer changes over all job 400 rim grid phases, excluding peak selection."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.measure_workcell_pin_depth_map import local_parts


def study(root, data):
    keys = ("rim-depth","diagonal","pixel-change")
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes() for k in keys}
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    depth,manifest,selected = map(json.loads,raw.values())
    if any(selected["inputs"][k]!=hashes[k] for k in keys[:2]):
        raise ValueError("Changed camera inputs")
    pitch = depth["pitch_um"]
    radius = depth["radius_um"]
    origin = np.array(depth["vertex_m"])[[0,2]]
    peaks = {tuple(r["phase_um"]):r for r in selected["rows"]}
    centers = []
    for row in depth["rows"]:
        dx,dz = row["phase_um"]
        u,v = np.meshgrid((np.arange(48)-23.5)*pitch+dx,(15.5-np.arange(32))*pitch+dz)
        inside = u*u+v*v <= radius**2
        if inside.sum()!=row["rays"]:
            raise ValueError("Pixel count changed")
        for x,z in zip(u[inside],v[inside],strict=True):
            peak = (dx,dz) in peaks and [x,z]==row["at_xz_um"]
            centers.append((int(x),int(z),dx,dz,peak))
    parts = {}
    for name,digest in manifest["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        parts[name] = local_parts(trimesh.load_scene(path,process=False),origin,(radius+pitch/2)*1e-6)
    rows = []
    for n in (32,64,128):
        # All phases share one subpixel lattice because their offsets are quarter pixels.
        step = pitch/n
        grid = np.arange(-radius-pitch/2+step/2,radius+pitch/2,step)*1e-6
        x,z = np.meshgrid(origin[0]+grid,origin[1]+grid)
        maps = [first_hits(parts[k],1,1,x,z)[0] for k in ("workcell.glb","decoded.glb")]
        counts = dict(all_centers=len(centers),selected=0,other=0,reverse=0,large=0)
        switches = []
        for u,v,dx,dz,peak in centers:
            i,j = int((v+radius)/step),int((u+radius)/step)
            a,b = [m[i:i+n,j:j+n] for m in maps]
            if not (np.isfinite(a).all() and np.isfinite(b).all()):
                raise ValueError("Incomplete footprint")
            first,second = np.median(a),np.median(b)
            delta = float((second-first)*1000)
            if peak:
                control, = [s for s in peaks[dx,dz]["samples"] if s["n"]==n]
                if abs(delta-control["change_mm"]["median"])>1e-6:
                    raise ValueError("Peak replay changed")
            if first<=.770<second or second<=.770<first:
                counts["selected" if peak else "other"] += 1
                counts["reverse"] += int(second<first)
                switches.append(dict(xz_um=[u,v],phase_um=[dx,dz],peak=peak,change_mm=delta))
            counts["large"] += int(abs(delta)>25)
        rows.append(dict(n=n,counts=counts,switches=switches))
    return dict(inputs=hashes,threshold_mm=770,rows=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
