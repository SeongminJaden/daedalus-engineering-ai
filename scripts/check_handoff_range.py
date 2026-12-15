"""Level-head range budget for the final job 400 reallocated exposure."""
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_fifth_field import field_widths
from scripts.check_oblique_spots import measure


def range_budget(means,standoff,allowance):
    return [math.floor(standoff-means.max()-allowance),
            math.ceil(standoff-means.min()+allowance)]


def study(root,data):
    raw = {k:(data/f"workcell-web-400-{k}.json").read_bytes()
           for k in ("return-handoff","return-tracking","diagonal","magnitudes")}
    handoff,tracking,control,poses = map(json.loads,raw.values())
    if handoff["sha256"]!=tracking["sha256"] or handoff["sha256"]!=control["sha256"]:
        raise ValueError("Mesh controls differ")
    if handoff["route_sha256"]!=tracking["route_sha256"] or handoff["target"]!="bushing-2-8":
        raise ValueError("Unexpected handoff")
    pivot = np.array(handoff["start_xz_mm"])*1000
    if not np.allclose(pivot,[750,16005]):
        raise ValueError("Expected the 90 degree view at -750 µm")
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    local = pattern @ np.array([[0,1],[-1,0]])-pivot
    square = poses["square"]
    dx,dz = square["center_um"]
    radius = square["radius_um"]
    shifts = np.arange(-50,51,5)
    keep = np.array([max(abs(x-dx),abs(z-dz))<=radius for x in shifts for z in shifts])
    visible = field_widths(local,45,5,200)[keep]<=4500
    active = visible.any(axis=0)
    if not visible.any(axis=1).all():
        raise ValueError("A registration has no complete spot")
    results = {}
    for filename,digest in handoff["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        mesh, = [m for m in trimesh.load_scene(path,process=False).dump()
                 if m.metadata["name"]==handoff["target"]]
        tri = mesh.triangles*1e6-[670000+pivot[0],787250,-690000+pivot[1]]
        # For level parallel rays, vertical translations change only the range.
        samples = []
        for step in (5,2.5):
            _,height,_ = measure(tri,local[active]+[dx,dz],np.eye(3),step,registration=True,radius=radius)
            samples.append((height+250)[visible[:,active]])
        means = np.concatenate(samples)
        t = tracking["results"][filename]
        allowance = t["vertical_loss_um"]+1000*control["depth_bound_mm"]
        rows = []
        for case,plan in zip(handoff["results"][filename]["cases"],t["frontier"],strict=True):
            if case["peak_um"]!=plan["peak_um"]:
                raise ValueError("Changed schedule order")
            standoff = 250+plan["endpoint_lift_um"][0]
            rows.append(dict(peak_um=case["peak_um"],standoff_um=standoff,
                             required_um=range_budget(means,standoff,allowance)))
        results[filename] = dict(cases=rows,allowance_um=allowance,
                                 max_step_difference_um=float(abs(samples[0]-samples[1]).max()))
    ranges = [c["required_um"] for r in results.values() for c in r["cases"]]
    return dict(inputs={k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},
                target=handoff["target"],registrations=len(visible),visible_pairs=int(visible.sum()),
                site_indices=np.flatnonzero(active).tolist(),common_um=[min(x for x,y in ranges),max(y for x,y in ranges)],
                results=results)


if __name__=="__main__":
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),
                     indent=2,allow_nan=False))
