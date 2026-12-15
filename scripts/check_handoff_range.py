"""Level-head range budget for the final job 400 reallocated exposure."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets, ray_heights
from scripts.check_fifth_field import field_widths
from scripts.check_oblique_spots import measure


def range_budget(means,standoff,allowance):
    return [math.floor(standoff-means.max()-allowance),
            math.ceil(standoff-means.min()+allowance)]


def ray_extrema(field,step,visible):
    """Select complete 80 µm squares at the archived 5 µm registration spacing."""
    width = int(80/step)+1
    stride = int(5/step)
    spots = np.lib.stride_tricks.sliding_window_view(field,(width,width),axis=(0,1))
    registration,site = np.nonzero(visible)
    x,z = np.unravel_index(registration,spots[::stride,::stride].shape[:2])
    windows = spots[x*stride,z*stride,site]
    return dict(step_um=step,min_um=float(windows.min()),max_um=float(windows.max()),
                samples_per_spot=width**2)


def study(root,data,*,rays=False):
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
    all_visible = field_widths(local,45,5,200)<=4500
    visible = all_visible[keep]
    active = visible.any(axis=0)
    if not visible.any(axis=1).all():
        raise ValueError("A registration has no complete spot")
    results = {}
    for filename,digest in handoff["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Mesh changed")
        scene = trimesh.load_scene(path,process=False).dump()
        mesh, = [m for m in scene
                 if m.metadata["name"]==handoff["target"]]
        tri = mesh.triangles*1e6-[670000+pivot[0],787250,-690000+pivot[1]]
        # For level parallel rays, vertical translations change only the range.
        samples = []
        for step in (5,2.5):
            _,height,_ = measure(tri,local[active]+[dx,dz],np.eye(3),step,registration=True,radius=radius)
            samples.append((height+250)[visible[:,active]])
        means = np.concatenate(samples)
        if rays:
            parts = [(m.metadata["name"],m) for m in scene]
            extrema = []
            for step in (5,2.5,1.25):
                field = ray_heights(parts,handoff["target"],np.array([.67,-.69]),
                                    (local+pivot)[active],step)*1000
                extrema.append(ray_extrema(field,step,all_visible[:,active]&keep[:,None]))
            limits = np.array([extrema[-1]["min_um"],extrema[-1]["max_um"]])
        t = tracking["results"][filename]
        allowance = t["vertical_loss_um"]+1000*control["depth_bound_mm"]
        rows = []
        for case,plan in zip(handoff["results"][filename]["cases"],t["frontier"],strict=True):
            if case["peak_um"]!=plan["peak_um"]:
                raise ValueError("Changed schedule order")
            standoff = 250+plan["endpoint_lift_um"][0]
            rows.append(dict(peak_um=case["peak_um"],standoff_um=standoff,
                             required_um=range_budget(means,standoff,allowance)))
            if rays:
                rows[-1]["mean_required_um"] = rows[-1]["required_um"]
                rows[-1]["required_um"] = range_budget(limits,standoff,allowance)
        results[filename] = dict(cases=rows,allowance_um=allowance,
                                 max_step_difference_um=float(abs(samples[0]-samples[1]).max()))
        if rays:
            results[filename]["ray_extrema"] = extrema
    ranges = [c["required_um"] for r in results.values() for c in r["cases"]]
    return dict(inputs={k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},
                target=handoff["target"],registrations=len(visible),visible_pairs=int(visible.sum()),
                site_indices=np.flatnonzero(active).tolist(),common_um=[min(x for x,y in ranges),max(y for x,y in ranges)],
                results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rays",action="store_true",help="Check individual rays in the full scene")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),
                           rays=parser.parse_args().rays),
                     indent=2,allow_nan=False))
