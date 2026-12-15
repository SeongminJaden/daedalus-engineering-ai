"""Inspection head range budget for the final job 400 reallocated exposure."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets, ray_heights
from scripts.check_field_clearance import clip_xz, swept_peak
from scripts.check_fifth_field import field_widths
from scripts.check_oblique_spots import measure, pose_matrix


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


def continuous_extrema(triangles,center,half):
    """Check one complete top sheet over the square before using vertex heights."""
    uv = triangles[:,:,[0,2]]
    keep = ((uv.min(axis=1)<=center+half)&(uv.max(axis=1)>=center-half)).all(axis=1)
    faces = [(1,0,-half),(-1,0,-half),(0,1,-half),(0,-1,-half)]
    patches = []
    area = 0.
    for tri in triangles[keep]-[center[0],0,center[1]]:
        poly = np.array(clip_xz(tri,faces))
        # Workcell base and underside lie below the -1 mm separation plane.
        if not len(poly) or poly[:,1].max() < -1000:
            continue
        xz = poly[:,[0,2]]
        x,z = xz.T
        size = abs(x@np.roll(z,1)-z@np.roll(x,1))/2
        if size<1e-9 or poly[:,1].min()<=-1000:
            raise ValueError("Ambiguous upper surface")
        for prior in patches:
            other = prior[:,[0,2]]
            edges = np.vstack([a-np.roll(a,1,axis=0) for a in (xz,other)])
            axes = edges[:,::-1]*[-1,1]
            axes = axes[np.linalg.norm(axes,axis=1)>1e-9]
            axes /= np.linalg.norm(axes,axis=1)[:,None]
            a,b = xz@axes.T,other@axes.T
            if not np.any((a.max(axis=0)<=b.min(axis=0)+1e-8)|(b.max(axis=0)<=a.min(axis=0)+1e-8)):
                raise ValueError("Overlapping top sheets")
        area += size
        patches.append(poly)
    if not math.isclose(area,4*half**2,rel_tol=1e-9):
        raise ValueError("Incomplete projected coverage")
    heights = np.concatenate(patches)[:,1]
    return dict(min_um=float(heights.min()),max_um=float(heights.max()),patches=len(patches))


def tilt_cases(triangles,sites,half,standoff,error,depth_error,*,correct=False):
    """Evaluate the underside and ray lengths in the rigid head frame."""
    # Bound the rotation of every vertex before culling distant triangles.
    angles = (0,.05,.1,.25,.5)
    max_lift = 64 if correct else 0
    centered = triangles-[0,standoff,0]
    reach = np.linalg.norm(centered,axis=2).max()+error+max_lift
    pad = 2*reach*math.sin(math.radians(max(angles))/2)
    xz = centered[:,:,[0,2]]
    keep = ((xz.min(axis=1)<=4000+pad)&(xz.max(axis=1)>=-4000-pad)).all(axis=1)
    nearby = centered[keep]
    def evaluate(angle,lift,with_range):
        gaps,depths = [],[]
        for axis in (range(0,360,45) if angle else [0]):
            rot = pose_matrix(axis,angle)
            for shift in (-error,0,error):
                local = (nearby-[0,shift+lift,0])@rot
                gap = -swept_peak(local,np.zeros(2),np.zeros(2),half=4000)
                gaps.append((gap,axis,shift))
                if with_range:
                    for site in sites:
                        patch = continuous_extrema(local,site,half)
                        depths.extend([-patch["max_um"],-patch["min_um"]])
        gap,axis,shift = min(gaps)
        row = dict(tilt_deg=angle,poses=len(gaps),min_normal_gap_um=gap,
                   limiting_axis_deg=axis,limiting_shift_um=shift,
                   below_reserve=sum(g<100 for g,_,_ in gaps))
        if with_range:
            row["range_um"] = [math.floor(min(depths)-depth_error),math.ceil(max(depths)+depth_error)]
        return row

    if correct:
        # Raising the head changes the projected footprint. Reclip even at
        # intermediate lifts instead of assuming clearance increases linearly.
        best = {}
        for lift in range(max_lift+1):
            trial = [evaluate(angle,lift,False) for angle in angles]
            for row in trial:
                if not row["below_reserve"]:
                    best.setdefault(row["tilt_deg"],lift)
            if all(not r["below_reserve"] for r in trial):
                break
        else:
            raise ValueError("No passing lift in the tested range")
        cases = []
        for angle in angles:
            first = best[angle]
            adaptive = evaluate(angle,first,True)
            fixed = evaluate(angle,lift,True)
            previous = evaluate(angle,first-1,False)["min_normal_gap_um"] if first else None
            cases.append(dict(tilt_deg=angle,minimum_lift_um=first,previous_gap_um=previous,
                              adaptive=adaptive,fixed=fixed))
        return dict(fixed_lift_um=lift,cases=cases)
    return [evaluate(angle,0,True) for angle in angles]


def study(root,data,*,rays=False,continuous=False,tilt=False,correct=False):
    tilt = tilt or correct
    continuous = continuous or tilt
    rays = rays or continuous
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
        if continuous:
            if not visible[:,active].all():
                raise ValueError("Require complete registered squares for each selected site")
            triangles = np.concatenate([m.triangles for m in scene])*1e6-[670000,787000,-690000]
            patches = [continuous_extrema(triangles,pt,40+radius)
                       for pt in (local+pivot)[active]+[dx,dz]]
            limits = np.array([min(p["min_um"] for p in patches),max(p["max_um"] for p in patches)])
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
        if continuous:
            results[filename]["continuous_sites"] = patches
        if tilt:
            fastest = min(handoff["results"][filename]["cases"],key=lambda c:c["total_ms"])
            selected, = [c for c in rows if c["peak_um"]==fastest["peak_um"]]
            relative = triangles-[pivot[0],0,pivot[1]]
            sites = local[active]+[dx,dz]
            results[filename]["tested_standoff_um"] = selected["standoff_um"]
            results[filename]["tilt_cases"] = tilt_cases(relative,sites,40+radius,
                selected["standoff_um"],t["vertical_loss_um"],1000*control["depth_bound_mm"])
            if correct:
                results[filename]["correction"] = tilt_cases(relative,sites,40+radius,
                    selected["standoff_um"],t["vertical_loss_um"],1000*control["depth_bound_mm"],correct=True)
    ranges = [c["required_um"] for r in results.values() for c in r["cases"]]
    report = dict(inputs={k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},
                target=handoff["target"],registrations=len(visible),visible_pairs=int(visible.sum()),
                site_indices=np.flatnonzero(active).tolist(),common_um=[min(x for x,y in ranges),max(y for x,y in ranges)],
                results=results)
    if tilt:
        report["level_common_um"] = report.pop("common_um")
        spans = [c["range_um"] for r in results.values() for c in r["tilt_cases"]]
        report["tested_common_um"] = [min(x for x,y in spans),max(y for x,y in spans)]
    if correct:
        for strategy in ("adaptive","fixed"):
            spans = [c[strategy]["range_um"] for r in results.values() for c in r["correction"]["cases"]]
            report[strategy+"_common_um"] = [min(x for x,y in spans),max(y for x,y in spans)]
    return report


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--correct",action="store_true",help="Size whole-micrometre vertical corrections")
    parser.add_argument("--tilt",action="store_true",help="Check the fastest handoff at small head tilts")
    parser.add_argument("--continuous",action="store_true",help="Clip full spot footprints against the scene")
    parser.add_argument("--rays",action="store_true",help="Check individual rays in the full scene")
    args = parser.parse_args()
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),
                           rays=args.rays,continuous=args.continuous,tilt=args.tilt,correct=args.correct),
                     indent=2,allow_nan=False))
