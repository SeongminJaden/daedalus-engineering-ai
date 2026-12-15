"""Bound vertical spot ranges relative to the tilted underside at scheduled stops."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets,read_spots
from scripts.check_field_travel import center
from scripts.check_fifth_field import field_widths


def range_bounds(heights,relative,standoff,tilt,lateral,allowance):
    """Worst slope azimuth points along the most distant offset-box corner."""
    radius = np.linalg.norm(np.abs(relative)+lateral,axis=-1)
    span = radius*math.tan(math.radians(tilt))+allowance
    return standoff-heights-span,standoff-heights+span


def study(root,data,step=5):
    tilt_raw = (data/"workcell-web-400-tilt.json").read_bytes()
    tilt = json.loads(tilt_raw)
    routes = (data/"workcell-web-400-roll-travel.json").read_bytes()
    control_raw = (data/"workcell-web-400-diagonal.json").read_bytes()
    control = json.loads(control_raw)
    if hashlib.sha256(routes).hexdigest()!=tilt["route_sha256"] or control["sha256"]!=tilt["sha256"]:
        raise ValueError("Route or scene mismatch")
    angles = control["plan"]["best"]["angles_deg"]
    stops = sorted({(s["angle_deg"],s["offset_um"]) for case in json.loads(routes)["cases"]
                    if case["roll_speed_deg_s"]==90 for route in case["routes"] for s in route["stops"]})
    if set(angles)!={a for a,x in stops}:
        raise ValueError("Inspection directions changed")
    selected = {r["name"] for r in control["rows"]}
    offsets = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    shifts = np.array([(x,z) for x in range(-50,51,5) for z in range(-50,51,5)])
    allowance = tilt["vertical_um"]+1000*control["depth_bound_mm"]
    cases = [dict(tilt_deg=c["tilt_deg"],standoff_um=250+c["common_sufficient_lift_um"],results={})
             for c in tilt["cases"]]
    for filename,digest in tilt["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed workcell")
        scene = [(m.metadata["name"],m) for m in trimesh.load_scene(path,process=False).dump()]
        for case in cases:
            case["results"][filename] = {"original":{},"additional":{}}
        for angle in angles:
            c,s = np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
            points = offsets @ np.array([[c,s],[-s,c]])
            patterns = []
            for a,delta in stops:
                if a!=angle:
                    continue
                local = points-np.array(center(a,delta))*1000
                visible = field_widths(local,(angle+45)%90,5,tilt["lateral_um"])<=4500
                patterns.append((delta,local+shifts[:,None,:],visible))
            for tray,x in enumerate((.06,.33,.60,.87)):
                for j in range(9):
                    name = f"bushing-{tray}-{j}"
                    group = "original" if name in selected else "additional"
                    axis = np.array([x+(j%3-1)*.07,-.62-(j//3-1)*.07])
                    heights = read_spots(scene,name,axis,points,step)*1000
                    for delta,relative,visible in patterns:
                        if not visible.any():
                            continue
                        for case in cases:
                            result = case["results"][filename][group]
                            low,high = range_bounds(heights,relative,case["standoff_um"],case["tilt_deg"],
                                                    tilt["lateral_um"],allowance)
                            low[~visible] = np.inf
                            high[~visible] = -np.inf
                            for key,index,values,sign in (("near",low.argmin(),low,1),("far",high.argmax(),high,-1)):
                                value = float(values.flat[index])
                                if key not in result or sign*value<sign*result[key]["distance_um"]:
                                    shift,site = divmod(int(index),8)
                                    result[key] = dict(distance_um=value,name=name,angle_deg=angle,offset_um=delta,
                                        shift_um=shifts[shift].tolist(),site=site,height_um=float(heights[shift,site]),
                                        relative_um=relative[shift,site].tolist())
    for case in cases:
        for groups in case["results"].values():
            for row in groups.values():
                row["range_um"] = [math.floor(row["near"]["distance_um"]),math.ceil(row["far"]["distance_um"])]
    return dict(tilt_sha256=hashlib.sha256(tilt_raw).hexdigest(),control_sha256=hashlib.sha256(control_raw).hexdigest(),
                step_um=step,field_side_um=4500,roll_radius_deg=5,stops=len(stops),lateral_um=tilt["lateral_um"],allowance_um=allowance,cases=cases)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=float,choices=(2.5,5),default=5)
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),parser.parse_args().step),
                     indent=2,allow_nan=False))
