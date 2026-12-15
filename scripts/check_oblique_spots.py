"""Replay nominal inspection sites with the rays rigidly attached to a tilted head."""
import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import trimesh
from scipy.spatial.transform import Rotation

from scripts.check_bushing_transfer import mirrored_offsets
from scripts.check_field_travel import center
from scripts.check_fifth_field import field_widths
from scripts.check_hinge_scan import spot_average
from scripts.measure_roller_visibility import first_hits


def measure(triangles,local,rot,step,*,registration=False,radius=50):
    """Head coordinates in micrometres, origin on the underside, rays along -Y."""
    extent = 40+radius if registration else 40
    grid = np.arange(-extent,extent+step,step)
    x,z = (local+np.array([(i,j) for i in grid for j in grid])[:,None,:]).transpose(2,0,1)
    tri = triangles @ rot
    uv = tri[:,:,[0,2]]
    keep = ((uv.min(axis=1)<=[x.max(),z.max()]) & (uv.max(axis=1)>=[x.min(),z.min()])).all(axis=1)
    depth,_ = first_hits([("target",SimpleNamespace(triangles=tri[keep]))],1,1,x,z)
    if not np.isfinite(depth).all() or (depth>=0).any():
        raise ValueError("Expected a forward hit at every site")
    def means(values):
        field = spot_average(values.reshape(len(grid),len(grid),-1),int(40/step))
        stride = int(5/step)
        return field[::stride,::stride].reshape(-1,len(local)) if registration else field.ravel()
    world = np.stack([x,depth,z],axis=-1) @ rot.T
    return means(-depth),means(world[:,:,1]),np.hypot(world[:,:,0]-x,world[:,:,2]-z).max()


def confirm(routes,counts,targets):
    """Repeated visits at the same direction share one potential fault."""
    from scripts.check_probe_order import protected_by_votes

    names = sorted({key[0] for key in counts})
    cases = []
    for route in routes:
        totals = {}
        for name in names:
            directions = {}
            for stop in route["stops"]:
                angle = stop["angle_deg"]
                n = counts[name,angle,stop["offset_um"]]
                directions[angle] = directions.get(angle,0)+n*stop["exposures"]
            totals[name] = [directions[a] for a in sorted(directions)]
        ids = [name for name,v in totals.items() if protected_by_votes(v,2)]
        cases.append(dict(visits=route["visits"],confirmed=ids,missing_targets=sorted(targets-set(ids)),
                          directional_totals=totals))
    return cases


def centered_square(mask,grid):
    """Largest complete grid square around a calibrated common offset."""
    from scipy.ndimage import distance_transform_cdt

    side = int(np.sqrt(len(grid)))
    padded = np.pad(mask.reshape(side,side),1)
    distance = distance_transform_cdt(padded,metric="chessboard")[1:-1,1:-1].ravel()
    if not distance.max():
        return None
    best = min(grid[distance==distance.max()].tolist(),key=lambda g:(sum(v*v for v in g),g))
    return dict(center_um=best,radius_um=5*(int(distance.max())-1))


def pose_matrix(axis,deg):
    if isinstance(axis,str):
        return Rotation.from_euler(axis,deg,degrees=True).as_matrix()
    # Axis azimuth in XZ. Keep the total rotation at the housing tilt limit.
    a = np.deg2rad(axis)
    return Rotation.from_rotvec(np.deg2rad(deg)*np.array([np.cos(a),0,np.sin(a)])).as_matrix()


def registration_counts(mesh,pattern,stops,standoff,step,source,part,poses,square=None,*,yaw_error=0,return_departures=False):
    tray,j = map(int,(part or "bushing-1-8").split("-")[1:])
    x = (60+270*tray+(j%3-1)*70)*1000
    z = (-620-(j//3-1)*70)*1000
    counts = {}
    for angle,offset in stops:
        theta = np.deg2rad(angle)
        c,s = np.cos(theta),np.sin(theta)
        pivot = np.array(center(angle,offset))*1000
        local = pattern @ np.array([[c,s],[-s,c]])-pivot
        visible = field_widths(local,(angle+45)%90,5,200)<=4500
        radius = 50
        if square:
            radius = square["radius_um"]
            dx,dz = square["center_um"]
            local = local+[dx,dz]
            ix,iz = (dx+50)//5,(dz+50)//5
            r = radius//5
            visible = visible.reshape(21,21,-1)[ix-r:ix+r+1,iz-r:iz+r+1].reshape(-1,len(local))
        if square:
            active = visible.any(axis=0)
            local,visible = local[active],visible[:,active]
        tri = mesh.triangles*1e6-[x+pivot[0],787000+standoff,z+pivot[1]]
        values = []
        for axis,deg in poses:
            rot = pose_matrix(axis,deg)
            if yaw_error:
                rot = rot @ pose_matrix("y",-yaw_error)
            _,h,_ = measure(tri,local,rot,step,registration=True,radius=radius)
            absolute = abs(h+standoff)
            if source and (absolute[visible]>175).any():
                raise ValueError("Source height outside gate")
            if return_departures:
                departures = h+standoff if return_departures=="signed" else absolute
                values.append(np.where(visible,departures,0.))
            else:
                values.append(((absolute>225)&visible).sum(axis=1))
        counts[angle,offset] = values
    return counts


def registration_case(mesh,pattern,stops,routes,standoff,step,source,*,part=None):
    counts = registration_counts(mesh,pattern,stops,standoff,step,source,part,[("x",0),("x",-2)])
    minimum = {k:np.minimum(*v) for k,v in counts.items()}
    shifts = np.arange(-50,51,5)
    grid = np.array([(x,z) for x in shifts for z in shifts])
    cases = []
    for route in routes:
        passes = []
        for i in range(3):
            by_angle = {}
            for stop in route["stops"]:
                a = stop["angle_deg"]
                key = a,stop["offset_um"]
                hits = minimum[key] if i==2 else counts[key][i]
                by_angle[a] = by_angle.get(a,0)+stop["exposures"]*hits
            passes.append(np.sort(list(by_angle.values()),axis=0)[:3].sum(axis=0)>2)
        level,tilted,both = passes
        if part:
            cases.append(both)
            continue
        cases.append(dict(visits=route["visits"],level=int(level.sum()),tilted=int(tilted.sum()),
                          lost=int((level&~tilted).sum()),gained=int((~level&tilted).sum()),
                          nominal=[bool(p[220]) for p in passes],mixed=int(both.sum()),
                          mixed_square=centered_square(both,grid),
                          mixed_z_by_x_um={str(x):grid[both & (grid[:,0]==x),1].tolist() for x in shifts},
                          nearest_mixed_um=min((list(map(int,g)) for g in grid[both]),
                              key=lambda g:(sum(v*v for v in g),g),default=None)))
    return cases


def transfer_summary(masks,targets,grid,center,radius):
    window = (np.abs(grid-center)<=radius).all(axis=1)
    nominal = (grid==0).all(axis=1)
    chosen = (grid==center).all(axis=1)
    protected = [k for k,v in masks.items() if v[window].all()]
    baseline = [k for k,v in masks.items() if v[nominal].all()]
    selected = [k for k,v in masks.items() if v[chosen].all()]
    joint = np.logical_and.reduce([masks[k] for k in sorted(targets)])
    return dict(nominal=baseline,center=selected,entire_window=protected,
                lost=sorted(set(baseline)-set(selected)),gained=sorted(set(selected)-set(baseline)),
                target_cells=int(joint[window].sum()),window_cells=int(window.sum()),
                missed_targets=sorted(targets-set(protected)))


def stop_minima(counts,window,pose_count):
    # All sites at a stop share one shift and one pose. Only then minimize.
    return {key:int(np.min(np.asarray(values[:pose_count])[:,window])) for key,values in counts.items()}


def independent_study(meshes,pattern,stops,routes,standoff,step,source,grid,square,targets,diagonal=False):
    poses = [("x",0),("x",-2),("x",2),("z",-2),("z",2)]
    windows = [(2,10),(5,0),(5,5),(5,10)]
    if diagonal:
        poses.extend((a,2) for a in range(45,360,90))
        poses.extend((a/2,2) for a in range(45,720,90))
        windows = [(5,10),(9,10),(17,10)]
    grid = grid[(np.abs(grid-square["center_um"])<=square["radius_um"]).all(axis=1)]
    samples = {case:{} for case in windows}
    for tray in range(4):
        for j in range(9):
            name = f"bushing-{tray}-{j}"
            counts = registration_counts(meshes[name],pattern,stops,standoff,step,source,name,poses,square)
            for n,r in windows:
                window = (np.abs(grid-square["center_um"])<=r).all(axis=1)
                minima = stop_minima(counts,window,n)
                samples[n,r].update({(name,a,d):v for (a,d),v in minima.items()})
    cases = []
    for (n,r),counts in samples.items():
        plans = confirm(routes,counts,targets)
        for plan in plans:
            totals = plan.pop("directional_totals")
            plan["calibration_counts"] = totals["bushing-1-8"]
            plan["missed_counts"] = {k:totals[k] for k in plan["missing_targets"]}
        cases.append(dict(poses=poses[:n],radius_um=r,plans=plans))
    return cases


def magnitude_study(meshes,pattern,stops,routes,standoff,step,source,square,targets):
    poses = [(0,0)]+[(a,d) for d in (2,.5,1,1.5) for a in range(0,360,45)]
    limits = {}
    reductions = []
    for tray in range(4):
        for j in range(9):
            name = f"bushing-{tray}-{j}"
            counts = registration_counts(meshes[name],pattern,stops,standoff,step,source,name,poses,square)
            for (angle,offset),values in counts.items():
                values = np.asarray(values)
                endpoints = values[:9].min(axis=0)
                worst = values.min(axis=0)
                limits[name,angle,offset] = int(worst.min())
                if (worst<endpoints).any():
                    reductions.append(dict(name=name,angle_deg=angle,offset_um=offset,
                        affected_shifts=int((worst<endpoints).sum()),before=int(endpoints.min()),
                        after=int(worst.min())))
    plans = confirm(routes,limits,targets)
    for plan in plans:
        totals = plan.pop("directional_totals")
        plan["outliers_after_two_directions"] = {k:int(sum(sorted(v)[:3])) for k,v in totals.items()}
    return dict(poses=poses,plans=plans,reductions=reductions,
                stops=[list(s) for s in stops],
                minima={name:[limits[name,a,d] for a,d in stops] for name in sorted({key[0] for key in limits})})


def study(root,data,step=5,parts=False,registration=False,transfer=False,independent=False,diagonal=False,magnitudes=False):
    independent = independent or magnitudes
    independent = independent or diagonal
    transfer = transfer or independent
    raw = (data/"workcell-web-400-roll-travel.json").read_bytes()
    tilt = json.loads((data/"workcell-web-400-tilt.json").read_bytes())
    control = json.loads((data/"workcell-web-400-diagonal.json").read_bytes())
    if hashlib.sha256(raw).hexdigest()!=tilt["route_sha256"] or tilt["sha256"]!=control["sha256"]:
        raise ValueError("Changed scene or route")
    standoff = 250+next(r["common_sufficient_lift_um"] for r in tilt["cases"] if r["tilt_deg"]==2)
    stops = sorted({(s["angle_deg"],s["offset_um"]) for case in json.loads(raw)["cases"]
                    if case["roll_speed_deg_s"]==90 for r in case["routes"] for s in r["stops"]})
    pattern = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    results = {}
    targets = {row["name"] for row in control["rows"]}
    routes = json.loads(raw)["cases"][0]["routes"]
    if transfer:
        calibration = (data/"workcell-web-400-oblique-registration.json").read_bytes()
        ref = json.loads(calibration)
        if ref["sha256"]!=tilt["sha256"] or ref["route_sha256"]!=tilt["route_sha256"]:
            raise ValueError("Changed registration control")
        square = ref["results"]["decoded.glb"][0]["mixed_square"]
        grid = np.array([(x,z) for x in range(-50,51,5) for z in range(-50,51,5)])
    for filename,digest in tilt["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
        if magnitudes:
            results[filename] = magnitude_study(meshes,pattern,stops,routes,standoff,step,
                                                filename=="workcell.glb",square,targets)
            continue
        if independent:
            results[filename] = independent_study(meshes,pattern,stops,routes,standoff,step,
                                                 filename=="workcell.glb",grid,square,targets,diagonal)
            continue
        if transfer:
            masks = [{} for r in routes]
            for tray in range(4):
                for j in range(9):
                    name = f"bushing-{tray}-{j}"
                    arrays = registration_case(meshes[name],pattern,stops,routes,standoff,step,
                                               filename=="workcell.glb",part=name)
                    for group,mask in zip(masks,arrays,strict=True):
                        group[name] = mask
            results[filename] = [dict(visits=r["visits"],**transfer_summary(m,targets,grid,square["center_um"],square["radius_um"]))
                                 for r,m in zip(routes,masks,strict=True)]
            continue
        if registration:
            results[filename] = registration_case(meshes["bushing-1-8"],pattern,stops,routes,standoff,step,
                                                  filename=="workcell.glb")
            continue
        summary,baseline = [],{}
        votes = {}
        def count(y):
            return int((abs(y+standoff)>225).sum())
        for axis,deg in (("x",-2),("x",2),("z",-2),("z",2)):
            rot = Rotation.from_euler(axis,deg,degrees=True).as_matrix()
            worst = None
            ranges,shifts,changes = [],[],[]
            for angle,offset in stops:
                theta = np.deg2rad(angle)
                c,s = np.cos(theta),np.sin(theta)
                pivot = np.array(center(angle,offset))*1000
                local = pattern @ np.array([[c,s],[-s,c]])-pivot
                sites = np.flatnonzero(field_widths(local,(angle+45)%90,5,200)[220]<=4500)
                for tray,x in enumerate((60,330,600,870)):
                    for j in range(9):
                        name = f"bushing-{tray}-{j}"
                        origin = [1000*(x+(j%3-1)*70)+pivot[0],787000+standoff,
                                  1000*(-620-(j//3-1)*70)+pivot[1]]
                        tri = meshes[name].triangles*1e6-origin
                        key = name,angle,offset
                        if key not in baseline:
                            baseline[key] = measure(tri,local[sites],np.eye(3),step)[1]
                        base = baseline[key]
                        distances,h,shift = measure(tri,local[sites],rot,step)
                        if parts:
                            if filename=="workcell.glb" and any((abs(y+standoff)>175).any() for y in (base,h)):
                                raise ValueError("Source exceeds the gate with depth error")
                            votes.setdefault(key,[count(base)]).append(count(h))
                            continue
                        ranges.extend(distances)
                        shifts.append(shift)
                        delta = abs(h-base)
                        i = int(delta.argmax())
                        if worst is None or delta[i]>worst["change_um"]:
                            worst = dict(name=name,angle_deg=angle,offset_um=offset,site=int(sites[i]),
                                change_um=float(delta[i]),level_height_um=float(base[i]+standoff),
                                tilted_height_um=float(h[i]+standoff))
                        for k in np.flatnonzero((abs(base+standoff)>225)!=(abs(h+standoff)>225)):
                            changes.append(dict(name=name,angle_deg=angle,offset_um=offset,site=int(sites[k]),
                                level_um=float(base[k]+standoff),tilted_um=float(h[k]+standoff)))
            if parts:
                continue
            summary.append(dict(axis=axis,tilt_deg=deg,sites=len(ranges),gate_changes=len(changes),changes=changes,
                                min_range_um=float(min(ranges)),max_range_um=float(max(ranges)),
                                max_ray_shift_um=float(max(shifts)),worst=worst))
        if parts:
            summary = {}
            for i,label in enumerate(("level","x_minus","x_plus","z_minus","z_plus","independent")):
                counts = {k:min(v) if i==5 else v[i] for k,v in votes.items()}
                summary[label] = confirm(routes,counts,targets)
            for label,pair in summary.items():
                for row,base in zip(pair,summary["level"],strict=True):
                    changed = sorted(set(row["confirmed"])^set(base["confirmed"]))
                    row["changes"] = {k:dict(level=base["directional_totals"][k],
                                            tilted=row["directional_totals"][k]) for k in changed}
            for pair in summary.values():
                for row in pair:
                    del row["directional_totals"]
        results[filename] = summary
    if transfer:
        return dict(calibration_sha256=hashlib.sha256(calibration).hexdigest(),step_um=step,
                    square=square,targets=sorted(targets),results=results)
    if registration:
        return dict(route_sha256=tilt["route_sha256"],sha256=tilt["sha256"],step_um=step,
                    name="bushing-1-8",standoff_um=standoff,results=results)
    if parts:
        return dict(route_sha256=tilt["route_sha256"],sha256=tilt["sha256"],step_um=step,
                    standoff_um=standoff,angles_deg=sorted(control["plan"]["best"]["angles_deg"]),
                    target_ids=sorted(targets),results=results)
    return dict(route_sha256=tilt["route_sha256"],sha256=tilt["sha256"],step_um=step,standoff_um=standoff,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=float,choices=(2.5,5),default=5)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--magnitudes",action="store_true",help="Check intermediate head tilt magnitudes in eight directions")
    mode.add_argument("--diagonal",action="store_true",help="Sweep horizontal tilt axes at a fixed two-degree amplitude")
    mode.add_argument("--independent",action="store_true",help="Allow a different registration and tilt at each stop")
    mode.add_argument("--transfer",action="store_true",help="Replay the frozen registration square across all trays")
    mode.add_argument("--registration",action="store_true",help="Replay bushing 1-8 across a shared registration grid")
    mode.add_argument("--parts",action="store_true",help="Compare part verdicts with one persistent fault and two missing returns")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2))
