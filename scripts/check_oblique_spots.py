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


def measure(triangles,local,rot,step):
    """Head coordinates in micrometres, origin on the underside, rays along -Y."""
    grid = np.arange(-40,40+step,step)
    x,z = (local+np.array([(i,j) for i in grid for j in grid])[:,None,:]).transpose(2,0,1)
    tri = triangles @ rot
    uv = tri[:,:,[0,2]]
    keep = ((uv.min(axis=1)<=[x.max(),z.max()]) & (uv.max(axis=1)>=[x.min(),z.min()])).all(axis=1)
    depth,_ = first_hits([("target",SimpleNamespace(triangles=tri[keep]))],1,1,x,z)
    if not np.isfinite(depth).all() or (depth>=0).any():
        raise ValueError("Expected a forward hit at every site")
    def means(values):
        return spot_average(values.reshape(len(grid),len(grid),-1),int(40/step)).ravel()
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


def study(root,data,step=5,parts=False):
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
    for filename,digest in tilt["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed mesh")
        meshes = {m.metadata["name"]:m for m in trimesh.load_scene(path,process=False).dump()}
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
    if parts:
        return dict(route_sha256=tilt["route_sha256"],sha256=tilt["sha256"],step_um=step,
                    standoff_um=standoff,angles_deg=sorted(control["plan"]["best"]["angles_deg"]),
                    target_ids=sorted(targets),results=results)
    return dict(route_sha256=tilt["route_sha256"],sha256=tilt["sha256"],step_um=step,standoff_um=standoff,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=float,choices=(2.5,5),default=5)
    parser.add_argument("--parts",action="store_true",help="Compare part verdicts with one persistent fault and two missing returns")
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2))
