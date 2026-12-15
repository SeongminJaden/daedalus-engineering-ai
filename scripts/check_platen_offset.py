"""Translate the loaded platen over the three roller profiles of job 400."""
import json
from pathlib import Path

import numpy as np

from scripts.measure_roller_platen_pitch import HALF_LENGTH, MAX_PITCH_DEG
from scripts.check_force_channels import force_grid, scaled_forces


def study(data):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    grid = read("opposite-peak-13")
    phases = [r["phase_deg"] for r in grid["rows"]]
    command = read("roller-persistence")["command_deg"]
    shifts = list(range(-10,11))
    def solve(lanes,settings,offsets):
        return [scaled_forces([lane-[dx,0] for lane in lanes],settings,1.) for dx in offsets]

    _,ticks,loads = force_grid(data,shifts,(command,None),center=grid["center"],
                               phase_pairs=phases,evaluate=solve,tick_indices=[25])
    a,b = (loads[key][:,0,0] for key in ("source","decoded"))
    x,y = a.max(axis=-1),b.max(axis=-1)
    delta = y-x
    def witness(index):
        i,j = np.unravel_index(index,x.shape)
        return dict(phase_deg=phases[i],shift_mm=shifts[j],source=a[i,j].tolist(),
                    web=b[i,j].tolist(),delta=delta[i,j])
    rows = []
    for j,dx in enumerate(shifts):
        s,w = x[:,j]>.4,y[:,j]>.4
        rows.append(dict(shift_mm=dx,source_only=int((s&~w).sum()),web_only=int((w&~s).sum()),
                         both_over=int((s&w).sum()),neither=int((~s&~w).sum()),
                         decreases=int((delta[:,j]<0).sum()),minimum_delta=delta[:,j].min(),
                         maximum_delta=delta[:,j].max()))
    # Bound clearance above either adjacent roller, even if its cylindrical
    # envelope enters the 150 mm platen footprint at the largest offset.
    span = HALF_LENGTH*1000+max(map(abs,shifts))
    axes = np.array(read("roller-width")["axes_xy_m"])*1000
    plan = read("phase-readback")
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==13)
    theta = np.deg2rad(ticks[0,0]/1000+base[1])
    settings = plan["settings"]
    bounds = {}
    hulls = read("roller-hulls")
    for key in ("source","decoded"):
        profiles = hulls[key]["xy_mm"]
        central = np.asarray(profiles[13]) @ [[np.cos(theta),np.sin(theta)],[-np.sin(theta),np.cos(theta)]]
        cx,cy = central[central[:,1].argmax()]
        floor = cy-settings["travel_mm"]/settings["stiffness_ratios"][1]-(span+abs(cx))*np.tan(np.deg2rad(MAX_PITCH_DEG))
        tops = []
        for index in (11,15):
            dx,dy = axes[index]-axes[13]
            radius = np.linalg.norm(profiles[index],axis=1).max()
            tops.append(dy+np.sqrt(max(0,radius**2-max(0,abs(dx)-span)**2)))
        bounds[key] = floor-max(tops)
        if bounds[key]<=0:
            raise ValueError("Extra roller contact cannot be excluded")
    return dict(adjacent_clearance_lower_mm=bounds,job=grid["job"],center=grid["center"],angle_deg=ticks[0,0]/1000,
                phase_count=len(phases),smallest_change=witness(delta.argmin()),
                largest_change=witness(delta.argmax()),rows=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
