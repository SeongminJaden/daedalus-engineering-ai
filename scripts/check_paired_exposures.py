"""Depth interval for both ends of the corrected final approach, job 400."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_fifth_field import field_widths
from scripts.check_handoff_range import tilt_cases


def exposure_sites(pattern,pivot,square,*,roll=45):
    """Select sites retained for every offset on the calibrated grid."""
    local = pattern-pivot
    axis = np.arange(-50,51,5)
    shifts = np.array([(x,z) for x in axis for z in axis])
    include = np.abs(shifts-square["center_um"]).max(axis=1)<=square["radius_um"]
    visible = field_widths(local,roll,5,200)[include]<=4500
    active = visible.all(axis=0)
    if not active.any() or not np.array_equal(active,visible.any(axis=0)):
        raise ValueError("Expected a stable nonempty set of visible sites")
    return np.flatnonzero(active).tolist(),local[active]+square["center_um"]


def study(root,data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes()
           for k in ("tilted-approach","handoff-correction","return-handoff","diagonal","magnitudes")}
    approach,correction,handoff,control,poses = map(json.loads,raw.values())
    hashes = {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
    if (any(approach["inputs"][k]!=hashes[k] for k in ("return-handoff","handoff-correction"))
            or any(correction["inputs"][k]!=hashes[k] for k in ("diagonal","magnitudes"))
            or handoff["sha256"]!=control["sha256"]):
        raise ValueError("Exposure controls changed")
    end = np.array(handoff["start_xz_mm"])*1000
    start = end-approach["travel_xz_um"]
    if handoff["target"]!="bushing-2-8" or not np.allclose([start,end],[[-250,16005],[750,16005]]):
        raise ValueError("Expected the final two 90 degree views")
    pattern = (mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985])@np.array([[0,1],[-1,0]])
    results = {}
    spans = []
    for name,digest in control["sha256"].items():
        path = root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        prior = approach["results"][name]
        standoff = prior["standoff_um"]+prior["extra_lift_um"]
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1e6-[670000,787000,-690000]
        views = []
        shared = set.intersection(*(set(exposure_sites(pattern,p,poses["square"])[0]) for p in (start,end)))
        for pivot in (start,end):
            ids,sites = exposure_sites(pattern,pivot,poses["square"])
            relative = triangles-[pivot[0],0,pivot[1]]
            def evaluate(points):
                return tilt_cases(relative,points,40+poses["square"]["radius_um"],
                                  standoff,50,1000*control["depth_bound_mm"])
            cases = evaluate(sites)
            common = evaluate(sites[[i in shared for i in ids]])
            gap = min(c["min_normal_gap_um"] for c in cases)
            if gap<prior["min_gap_by_extra_um"][-1]-1e-6:
                raise ValueError("Endpoint violates swept bound")
            interval = [min(c["range_um"][0] for c in cases),max(c["range_um"][1] for c in cases)]
            spans.append(interval)
            views.append(dict(pivot_xz_um=pivot.tolist(),site_indices=ids,min_gap_um=gap,
                              range_um=interval,shared_ids=sorted(shared),
                              shared_range_um=[min(c["range_um"][0] for c in common),
                                               max(c["range_um"][1] for c in common)],cases=cases))
        results[name] = dict(standoff_um=standoff,views=views)
    return dict(inputs=hashes,target=handoff["target"],results=results,
                common_um=[min(a for a,b in spans),max(b for a,b in spans)])


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
