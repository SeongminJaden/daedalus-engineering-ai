"""Vertical clearance of a translating square inspection head over archived job 400."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
import trimesh

from scripts.check_field_travel import center


def clip_xz(tri,faces):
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
    return poly


def swept_peak(triangles,start,end,half=4.):
    """Clip world-space triangles to the convex sweep in XZ and maximize Y."""
    triangles = np.asarray(triangles,dtype=float)
    square = np.array([[-half,-half],[-half,half],[half,-half],[half,half]])
    hull = ConvexHull(np.vstack((square+start,square+end)))
    faces = hull.equations
    distances = triangles[:,:,[0,2]] @ faces[:,:2].T + faces[:,2]
    inside = (distances<=1e-10).all(axis=2)
    best = float(triangles[:,:,1][inside].max(initial=-np.inf))
    partial = (~inside.all(axis=1) & (distances.min(axis=1)<=1e-10).all(axis=1)
               & (triangles[:,:,1].max(axis=1)>best))
    for tri in triangles[partial]:
        poly = clip_xz(tri,faces)
        if poly:
            best = max(best,max(p[1] for p in poly))
    return float(best)


def study(root,data,*,all_parts=False,lateral_um=0,dropouts=False):
    travel = "dropout" if dropouts else "roll"
    raw = (data/f"workcell-web-400-{travel}-travel.json").read_bytes()
    control = json.loads((data/"workcell-web-400-diagonal.json").read_bytes())
    if all_parts:
        control = json.loads((data/"workcell-web-400-quarter-turns.json").read_bytes())
    half = 4+lateral_um/1000
    routes = {}
    for case in json.loads(raw)["cases"]:
        if case["roll_speed_deg_s"]!=90:
            continue
        for route in ([case] if dropouts else case["routes"]):
            key = ("concurrent" if case["concurrent"] else "serial")+(case["plan"] if dropouts else str(route["visits"]))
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


def tilt_envelope(degrees):
    """Bound the projection change and vertical drop of a center-pivoted square."""
    theta = math.radians(degrees)
    radius_um = 4000*math.sqrt(2)
    return radius_um*(1-math.cos(theta)),radius_um*math.sin(theta)


def dropout_study(root,data):
    from scripts.check_field_standoff import lift_budget

    pad,drop = tilt_envelope(2)
    cases = []
    for drift,error in ((0,0),(200+pad,50+drop)):
        report = study(root,data,all_parts=True,lateral_um=drift,dropouts=True)
        for filename,rows in report["results"].items():
            if len({r["name"] for r in rows})!=36:
                raise ValueError("Expected four trays of nine bushings")
            for mode in ("serial","concurrent"):
                for plan in ("original","recovery","reallocated"):
                    key = mode+plan
                    subset = [dict(name=r["name"],gap_um={key:r["gap_um"][key]}) for r in rows]
                    changed = [r["name"] for r in rows if r["gap_um"][key]!=r["gap_um"][mode+"original"]]
                    missed = {r["name"]:dict(leg=r["peak_leg_index"][key],gap_um=r["gap_um"][key],
                                             stop_gap_um=r["stops_only_gap_um"][key])
                              for r in rows if r["gap_um"][key]<0<=r["stops_only_gap_um"][key]}
                    budget = lift_budget(subset,100,error)
                    cases.append(dict(mesh=filename,projection_expansion_um=drift,vertical_loss_um=error,
                                      changed_from_original=changed,missed_nominal_height_crossings=missed,
                                      lower_gap_at_681_um=budget["guaranteed_gap_um"]+681-budget["lift_um"],
                                      **budget))
    return dict(sha256=report["sha256"],route_sha256=report["route_sha256"],
                tilt_deg=2,lateral_um=200,vertical_um=50,reserve_um=100,cases=cases)


def tilt_study(root,data):
    from scripts.check_field_standoff import lift_budget

    raw = (data/"workcell-web-400-roll-travel.json").read_bytes()
    route = json.loads(raw)["cases"][0]["routes"][0]
    if route["visits"]!=16:
        raise ValueError("Changed witness route")
    stops = route["stops"]
    # Midpoint of leg 2, counted from the initial home position.
    midpoint = np.mean([center(s["angle_deg"],s["offset_um"]) for s in stops[1:3]],axis=0)
    scene = trimesh.load_scene(root/"decoded.glb",process=False).dump()
    mesh, = [m for m in scene if m.metadata["name"]=="bushing-3-4"]
    vertices = mesh.vertices*1000-[870,787,-620]
    vertex = vertices[vertices[:,1].argmax()]
    delta = vertex[[0,2]]-midpoint
    cases = []
    for degrees in (.5,1,2):
        expansion,drop = tilt_envelope(degrees)
        report = study(root,data,all_parts=True,lateral_um=200+expansion)
        bounds = {name:lift_budget(rows,100,50+drop) for name,rows in report["results"].items()}
        # Tilt toward the vertex. Inverting the projection stretches only
        # the downhill coordinate, which is parallel to delta by construction.
        theta = math.radians(degrees)
        local = delta/math.cos(theta)
        if abs(local).max()>4:
            raise ValueError("Witness falls outside the tilted square")
        gap = 250+483-50-vertex[1]*1000-1000*np.linalg.norm(delta)*math.tan(theta)
        cases.append(dict(tilt_deg=degrees,projection_pad_um=expansion,maximum_drop_um=drop,
                          lift_bounds=bounds,common_sufficient_lift_um=max(b["lift_um"] for b in bounds.values()),
                          witness_gap_at_483_um=float(gap),witness_minimum_lift_um=math.ceil(483+100-gap)))
    return dict(sha256=report["sha256"],route_sha256=report["route_sha256"],lateral_um=200,
                vertical_um=50,reserve_um=100,witness=dict(name="bushing-3-4",route="serial16",
                leg_index=2,fraction=.5,center_xz_mm=midpoint.tolist(),vertex_xyz_mm=vertex.tolist()),cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tilt",action="store_true",help="Bound horizontal-axis tilt about the underside center")
    mode.add_argument("--lateral",action="store_true",help="Sweep all 36 positions with independent X and Z errors")
    mode.add_argument("--dropouts",action="store_true",help="Compare three dropout plans across four trays")
    args = parser.parse_args()
    run = dropout_study if args.dropouts else tilt_study if args.tilt else lateral_study if args.lateral else study
    print(json.dumps(run(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai")),indent=2,allow_nan=False))
