"""Continuous clearance along the corrected final approach in archived job 400."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_field_clearance import swept_peak
from scripts.check_field_travel import center
from scripts.check_oblique_spots import pose_matrix


def approach_gap(triangles,delta,half=4000):
    """Sweep the scene relative to a stationary head, including normal motion."""
    # Extruding each triangle by the relative travel gives a triangular prism.
    # The first surface along any vertical line lies on an end or side face.
    ends = triangles+delta
    following = np.roll(triangles,-1,axis=1)
    sides = [np.stack(vertices,axis=2).reshape(-1,3,3) for vertices in
             ((triangles,following,ends),(following,following+delta,ends))]
    zero = np.zeros(2)
    return -swept_peak(np.concatenate([triangles,ends,*sides]),zero,zero,half)


def study(root,data):
    raw = {key:(data/f"workcell-web-400-{key}.json").read_bytes()
           for key in ("handoff-correction","return-handoff","dropout-travel")}
    correction,handoff,travel = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (hashes["return-handoff"]!=correction["inputs"]["return-handoff"] or
            hashes["dropout-travel"]!=handoff["route_sha256"]):
        raise ValueError("Route or handoff changed")
    plans = [c for c in travel["cases"] if c["plan"]=="reallocated"]
    previous, = {center(c["stops"][-2]["angle_deg"],c["stops"][-2]["offset_um"]) for c in plans}
    pivot = np.array(handoff["start_xz_mm"])*1000
    dx,dz = pivot-np.array(previous)*1000
    if not np.allclose([dx,dz],[1000,0]) or handoff["target"]!="bushing-2-8":
        raise ValueError("Unexpected final approach")
    results = {}
    for filename,digest in handoff["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        scene = trimesh.load_scene(path,process=False).dump()
        record = correction["results"][filename]
        standoff = record["tested_standoff_um"]+record["correction"]["fixed_lift_um"]
        triangles = np.concatenate([m.triangles for m in scene])*1e6-[670000+pivot[0],787000+standoff,-690000+pivot[1]]
        # Any point on a rotated 8 mm square projects within its circumradius.
        radius = np.sqrt(2)*4000
        uv = triangles[:,:,[0,2]]
        near = triangles[((uv.min(axis=1)<=radius)&(uv.max(axis=1)>=-radius-np.array([dx,dz]))).all(axis=1)]
        cases = []
        poses = []
        for row in record["correction"]["cases"]:
            angle = row["tilt_deg"]
            samples = []
            for axis in (range(0,360,45) if angle else [0]):
                rot = pose_matrix(axis,angle)
                delta = np.array([dx,0,dz])@rot
                for shift in (-50,0,50):
                    local = (near-[0,shift,0])@rot
                    gap = approach_gap(local,delta)
                    end = -swept_peak(local,np.zeros(2),np.zeros(2),half=4000)
                    poses.append((rot,delta,shift))
                    samples.append((gap,axis,shift,end))
            if abs(min(s[3] for s in samples)-row["fixed"]["min_normal_gap_um"])>1e-6:
                raise ValueError("Final pose replay changed")
            gap,axis,shift,end = min(samples)
            cases.append(dict(tilt_deg=angle,poses=len(samples),min_gap_um=gap,axis_deg=axis,
                              shift_um=shift,final_gap_same_pose_um=end,
                              below_reserve=sum(g<100 for g,_,_,_ in samples)))
        # Recheck every pose at each additional whole-micrometre height.
        minima = [min(row["min_gap_um"] for row in cases)]
        while minima[-1]<100 and len(minima)<=16:
            lift = len(minima)
            minima.append(min(approach_gap((near-[0,shift+lift,0])@rot,delta)
                              for rot,delta,shift in poses))
        if minima[-1]<100:
            raise ValueError("No sufficient correction in the tested interval")
        results[filename] = dict(standoff_um=standoff,cases=cases,
                                 extra_lift_um=len(minima)-1,min_gap_by_extra_um=minima)
    return dict(inputs=hashes,target=handoff["target"],travel_xz_um=[dx,dz],results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
