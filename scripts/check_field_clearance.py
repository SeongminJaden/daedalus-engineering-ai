"""Vertical clearance of a translating square inspection head over archived job 400."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
import trimesh

from scripts.check_field_travel import center


def swept_peak(triangles,start,end,half=4.):
    """Clip world-space triangles to the convex sweep in XZ and maximize Y."""
    square = np.array([[-half,-half],[-half,half],[half,-half],[half,half]])
    hull = ConvexHull(np.vstack((square+start,square+end)))
    faces = hull.equations
    distances = triangles[:,:,[0,2]] @ faces[:,:2].T + faces[:,2]
    inside = (distances<=1e-10).all(axis=2)
    best = float(triangles[:,:,1][inside].max(initial=-np.inf))
    partial = (~inside.all(axis=1) & (distances.min(axis=1)<=1e-10).all(axis=1)
               & (triangles[:,:,1].max(axis=1)>best))
    for tri in triangles[partial]:
        poly = list(tri)
        for a,b,c in faces:
            if not poly:
                break
            clipped = []
            prev = poly[-1]
            d = a*prev[0]+b*prev[2]+c
            for point in poly:
                e = a*point[0]+b*point[2]+c
                if (d<=0)!=(e<=0):
                    clipped.append(prev+(point-prev)*(d/(d-e)))
                if e<=0:
                    clipped.append(point)
                prev,d = point,e
            poly = clipped
        if poly:
            best = max(best,max(p[1] for p in poly))
    return float(best)


def study(root,data,*,all_parts=False,lateral_um=0):
    raw = (data/"workcell-web-400-roll-travel.json").read_bytes()
    control = json.loads((data/"workcell-web-400-diagonal.json").read_bytes())
    if all_parts:
        control = json.loads((data/"workcell-web-400-quarter-turns.json").read_bytes())
    half = 4+lateral_um/1000
    routes = {}
    for case in json.loads(raw)["cases"]:
        if case["roll_speed_deg_s"]!=90:
            continue
        for route in case["routes"]:
            key = ("concurrent" if case["concurrent"] else "serial")+str(route["visits"])
            routes[key] = [center(0,0)]+[center(s["angle_deg"],s["offset_um"]) for s in route["stops"]]+[center(0,0)]
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed workcell mesh")
        scene = trimesh.load_scene(path,process=False).dump()
        triangles = np.concatenate([m.triangles for m in scene])*1000
        lo,hi = triangles.min(axis=1),triangles.max(axis=1)
        rows = []
        for row in control["rows"]:
            name = row["name"]
            tray,j = map(int,name.split("-")[1:])
            axis = np.array([(60,330,600,870)[tray]+(j%3-1)*70,-620-(j//3-1)*70])
            reach = np.max(np.abs([p for path in routes.values() for p in path]))+half
            keep = ((lo[:,[0,2]]<=axis+reach)&(hi[:,[0,2]]>=axis-reach)).all(axis=1)
            local = triangles[keep]-[axis[0],787,axis[1]]
            cache = {}
            gaps,stationary,legs = {},{},{}
            for key,points in routes.items():
                peaks = []
                for a,b in zip(points,points[1:]):
                    edge = tuple(sorted((a,b)))
                    if edge not in cache:
                        cache[edge] = swept_peak(local,a,b,half)
                    peaks.append(cache[edge])
                legs[key] = int(np.argmax(peaks))
                gaps[key] = round(250-1000*max(peaks),6)
                for p in points:
                    if (p,p) not in cache:
                        cache[p,p] = swept_peak(local,p,p,half)
                stationary[key] = round(250-1000*max(cache[p,p] for p in points),6)
            rows.append(dict(name=name,gap_um=gaps,stops_only_gap_um=stationary,peak_leg_index=legs))
        results[filename] = rows
    return dict(route_sha256=hashlib.sha256(raw).hexdigest(),sha256=control["sha256"],
                side_mm=2*half if lateral_um else 8,underside_y_mm=787.25,results=results)


def lateral_study(root,data):
    from scripts.check_field_standoff import lift_budget

    original = (data/"workcell-web-400-field-clearance.json").read_bytes()
    prior = json.loads(original)
    selected = {r["name"] for r in prior["results"]["decoded.glb"]}
    cases = []
    for drift in (0,200):
        report = study(root,data,all_parts=True,lateral_um=drift)
        if report["sha256"]!=prior["sha256"] or report["route_sha256"]!=prior["route_sha256"]:
            raise ValueError("Input changed since the original clearance measurement")
        for filename,rows in report["results"].items():
            if len({r["name"] for r in rows})!=36:
                raise ValueError("Expected four trays of nine bushings")
            for group in ("original","additional"):
                subset = [r for r in rows if (r["name"] in selected)==(group=="original")]
                if not drift and group=="original" and subset!=prior["results"][filename]:
                    raise ValueError("Original clearance replay changed")
                gaps = {r["name"]:min(r["gap_um"].values()) for r in subset}
                cases.append(dict(mesh=filename,group=group,lateral_um=drift,
                                  worst_gap_before_lift_um=gaps,
                                  below_reserve_at_483=[name for name,g in gaps.items() if g+483-50<100],
                                  **lift_budget(subset,100,50)))
    return dict(control_sha256=hashlib.sha256(original).hexdigest(),vertical_error_um=50,
                reserve_um=100,common_lift_um=max(c["lift_um"] for c in cases),cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lateral",action="store_true",help="Sweep all 36 positions with independent X and Z errors")
    run = lateral_study if parser.parse_args().lateral else study
    print(json.dumps(run(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),indent=2,allow_nan=False))
