"""Follow the right support through a turn at the archived +9 mm platen shift."""
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

from scripts.check_force_channels import scaled_forces
from scripts.measure_roller_platen_pitch import HALF_LENGTH, MAX_PITCH_DEG


def study(data):
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())

    prior = read("platen-offset-13")
    case = prior["largest_change"]
    center,origin = prior["center"],prior["angle_deg"]
    dx = case["shift_mm"]
    plan,hulls,hashes = map(read,("phase-readback","roller-hulls","stiffness"))
    axes = np.array(read("roller-width")["axes_xy_m"])*1000
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==center)
    offsets = np.array(base)+[case["phase_deg"][0],0,case["phase_deg"][1]]
    settings = plan["settings"]
    step = .25
    angles = origin+np.arange(0,360,step)
    report = dict(job=prior["job"],center=center,shift_mm=dx,phase_deg=case["phase_deg"],
                  origin_deg=origin,step_deg=step,count=len(angles))
    for key,label in (("source","source"),("decoded","web")):
        if hulls[key]["sha256"]!=hashes[key]["sha256"]:
            raise ValueError("Changed profile set")
        profiles = [np.asarray(p) for p in hulls[key]["xy_mm"]]
        # A centered inscribed disk bounds the middle crown at every angle.
        span = HALF_LENGTH*1000+abs(dx)
        inner = -ConvexHull(profiles[center]).equations[:,-1].max()
        floor = inner-settings["travel_mm"]/settings["stiffness_ratios"][1]-span*np.tan(np.deg2rad(MAX_PITCH_DEG))
        tops = []
        for i in (center-2,center+2):
            x,y = axes[i]-axes[center]
            radius = np.linalg.norm(profiles[i],axis=1).max()
            tops.append(y+np.sqrt(max(0,radius**2-max(0,abs(x)-span)**2)))
        if floor<=max(tops):
            raise ValueError("Adjacent support may contact platen")
        def forces(angle):
            lanes = []
            for i,t in enumerate(np.deg2rad(angle+offsets),center-1):
                c,s = np.cos(t),np.sin(t)
                lanes.append(profiles[i] @ [[c,s],[-s,c]]+axes[i]-axes[center]-[dx,0])
            return scaled_forces(lanes,settings,1.)
        loads = np.array([forces(t) for t in angles])
        np.testing.assert_allclose(loads[0],case[label],rtol=0,atol=1e-9)
        right = loads[:,2]
        peak = right.argmax()
        edges = []
        for i in np.flatnonzero((right>.5)!=np.roll(right>.5,-1)):
            lo,hi = angles[i],angles[i]+step
            for _ in range(16):
                mid = (lo+hi)/2
                if (forces(mid)[2]>.5)==(right[i]>.5):
                    lo = mid
                else:
                    hi = mid
            edges.append(dict(entering=bool(right[i]<=.5),bracket_deg=[lo%360,hi%360],
                              right_share=[forces(lo)[2],forces(hi)[2]]))
        report[label] = dict(adjacent_gap_lower_mm=floor-max(tops),majority_count=int((right>.5).sum()),
                             peak_deg=angles[peak]%360,peak_loads=loads[peak].tolist(),transitions=edges)
    return report


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
