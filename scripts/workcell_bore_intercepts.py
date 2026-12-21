"""Resolve the axial positions of newly intercepted WEB 400 bore rays."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np

from scripts.workcell_bushing_edge import SITE, grid, pixels, normalize
from scripts.workcell_pin_visibility import bounds
from scripts.measure_bushing_entry_depth import entry_bracket
from scripts.workcell_comparison import minimum_radius, bushing_name

PARENT = "b11f3cabfcb85a01888917e3d0831b236a9ac21a2e9ba8a338d3deb8c1815116"
PIN = "5d10e02e57d30669693b917446ef989a6dc20a35afa58bfe096c5f3d4f34cb36"


def describe(depth, gap, xz):
    def witness(i):
        return dict(xz_mm=xz[i].tolist(),depth_mm=float(depth[i]),gap_mm=float(gap[i]))
    return dict(count=len(depth),inside_pin=int((gap<0).sum()),
                depth_bins_mm=[int(((depth>=a)&(depth<b)).sum()) for a,b in
                               zip([-np.inf,0,1,10,20,30,40,41],[0,1,10,20,30,40,41,np.inf])],
                first=witness(depth.argmin()),last=witness(depth.argmax()),
                deepest_radial_intrusion=witness(gap.argmin()),
                first_inside_pin=witness(np.flatnonzero(gap<0)[depth[gap<0].argmin()]) if (gap<0).any() else None)


def study(export):
    edge = pixels.archive("workcell-bushing-edge-v1.json",PARENT)
    pin = pixels.archive("workcell-pin-visibility-400.json",PIN)
    point, = [(n,x-.014,z) for n,x,z in pixels.labels.sites() if n==SITE]
    local = grid(40).reshape(-1,2)
    origin = np.array(point[1:])*1000
    xz = local+origin
    scenes = []
    hits = []
    for path,key in ((pixels.labels.ROOT/"complex-workcell-001.glb","source_sha256"),
                     (export,"candidate_sha256")):
        raw = path.read_bytes()
        if sha256(raw).hexdigest()!=pin[key]:
            raise ValueError("Changed scene")
        scenes.append(pixels.labels.load(raw))
        y,owners = pixels.labels.sample(scenes[-1],points=[point],offsets=local/1000)
        hits.append((y[0]*1000,normalize(owners[0])))
    gained = (hits[0][1]=="bin-3") & (hits[1][1]==SITE)
    if gained.sum()!=edge["rows"][-1]["gained"]:
        raise ValueError("Visibility count changed")
    box = bounds(scenes[0],SITE)*1000
    center = box.mean(axis=0)[[0,2]]
    radius = pin["pin_diameter_mm"]/2
    gap = np.linalg.norm(xz[gained]-center,axis=1)-radius
    depth = box[1,1]-hits[1][0][gained]
    mesh, = [m for m in scenes[1].dump() if bushing_name(m)==SITE]
    exact = minimum_radius(mesh.triangles[:,:,[0,2]]-center/1000)*1000-radius
    if abs(exact*1000-pin["gaps_um"][SITE])>1e-7 or gap.min()<exact-1e-8:
        raise ValueError("Inconsistent projected gap")
    bracket = entry_bracket(mesh.triangles,center/1000,radius_mm=radius,top=box[1,1]/1000+.003,
                            bottom=box[0,1]/1000-.003,tolerance=1e-8)
    if bracket is None or bracket[0]-3>depth[gap<0].min():
        raise ValueError("Surface sweep contradicts sampled interception")
    return dict(first_contact_mm=[d-3 for d in bracket],schema="daedalus.bore_intercepts.v1",parent_sha256=PARENT,pin_sha256=PIN,
                site=SITE,source_axis_xz_mm=center.tolist(),radius_mm=radius,
                projected_gap_mm=float(exact),intercepts=describe(depth,gap,xz[gained]),
                scope="First export hits on rays previously reaching the bin. Axial depth from "
                "source lip toward negative Y. Bin edges 0, 1, 10, 20, 30, 40, 41 mm. Negative "
                "radial gap places a surface point inside the pin sweep. Sampled entry depth "
                "is an upper bound on first contact, not a full-surface minimum.")


if __name__=="__main__":
    print(json.dumps(study(Path(sys.argv[1])),indent=2,allow_nan=False))
