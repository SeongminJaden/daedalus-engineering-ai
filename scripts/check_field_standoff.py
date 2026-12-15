"""Size a common vertical lift and spot-mean ranging interval for job 400."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_bushing_transfer import mirrored_offsets,read_spots


def lift_budget(rows,reserve_um,error_um):
    # Archived gaps are rounded to six decimals in micrometres.
    gap,name,route = min((gap,r["name"],key) for r in rows for key,gap in r["gap_um"].items())
    lower = gap-0.0000005
    lift = max(0,math.ceil(reserve_um+error_um-lower))
    return dict(lift_um=lift,limiting_target=name,route=route,
                guaranteed_gap_um=lower+lift-error_um,previous_gap_um=lower+lift-1-error_um if lift else None)


def spot_extrema(scene,control,step):
    local = mirrored_offsets(np.array(control["offsets_um"]))+[17005,-1985]
    samples = []
    for angle in control["plan"]["best"]["angles_deg"]:
        theta = np.deg2rad(angle)
        c,s = np.cos(theta),np.sin(theta)
        points = local @ np.array([[c,s],[-s,c]])
        for row in control["rows"]:
            name = row["name"]
            tray,j = map(int,name.split("-")[1:])
            axis = np.array([(.06,.33,.60,.87)[tray]+(j%3-1)*.07,-.62-(j//3-1)*.07])
            heights = read_spots(scene,name,axis,points,step)*1000
            for index in (heights.argmin(),heights.argmax()):
                shift,site = divmod(int(index),len(points))
                samples.append(dict(name=name,angle_deg=angle,site=site,
                    shift_um=[5*(shift//21)-50,5*(shift%21)-50],height_um=float(heights.flat[index])))
    return dict(highest=max(samples,key=lambda p:p["height_um"]),lowest=min(samples,key=lambda p:p["height_um"]))


def study(root,data,step=5):
    raw = (data/"workcell-web-400-field-clearance.json").read_bytes()
    clearance = json.loads(raw)
    prior = (data/"workcell-web-400-diagonal.json").read_bytes()
    control = json.loads(prior)
    if clearance["sha256"]!=control["sha256"]:
        raise ValueError("Scene control mismatch")
    error,reserve = 50,100
    results = {}
    for filename,digest in control["sha256"].items():
        path = root/filename
        if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
            raise ValueError("Changed scene")
        scene = [(m.metadata["name"],m) for m in trimesh.load_scene(path,process=False).dump()]
        rows = clearance["results"][filename]
        if [r["name"] for r in rows]!=[r["name"] for r in control["rows"]]:
            raise ValueError("Clearance target mismatch")
        results[filename] = dict(**lift_budget(rows,reserve,error),**spot_extrema(scene,control,step))
    lift = max(r["lift_um"] for r in results.values())
    standoff = round((clearance["underside_y_mm"]-787)*1000,6)+lift
    allowance = error+control["depth_bound_mm"]*1000
    for r in results.values():
        r["common_lift_gap_um"] = r["guaranteed_gap_um"]+lift-r["lift_um"]
        r["range_um"] = [math.floor(standoff-r["highest"]["height_um"]-allowance),
                         math.ceil(standoff-r["lowest"]["height_um"]+allowance)]
    return dict(clearance_sha256=hashlib.sha256(raw).hexdigest(),spot_control_sha256=hashlib.sha256(prior).hexdigest(),
                step_um=step,vertical_error_um=error,reserve_um=reserve,common_lift_um=lift,
                nominal_standoff_um=standoff,results=results)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=float,choices=(2.5,5),default=5)
    print(json.dumps(study(Path("artifacts/beta/complex-workcell-001"),Path("docs/physical_ai"),parser.parse_args().step),
                     indent=2,allow_nan=False))
