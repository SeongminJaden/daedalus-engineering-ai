"""Screen connector orientation, straight lead and mounting displacement on installed routes."""
import json
import math
from pathlib import Path

from projects.manipulator.drive_mount_gravity import _cable_routes,_cable_clearance


def study(data):
    prior = json.loads((data/"offset-grip-installation.json").read_text())
    clearance = prior["cable_clearance"]
    base = clearance["routes"]["harness"]
    rows = []
    for candidate in prior["rows"]:
        if not candidate["passes"]:
            continue
        y = candidate["y_mm"]/1000
        points = [[.02,0,0],[.02,y,0],[.20,y,0],[.20,0,0]]
        cable = dict(name="harness",points_m=points,bend_radii_m=prior["bend_radii_m"],
                     linear_density_kg_m=prior["linear_density_kg_m"])
        routes = _cable_routes([cable])
        def check(sign,shift,travel):
            ends = {name:dict(axis_tool=[0,sign,0],max_angle_rad=math.radians(5),
                              connector_point_m=point,max_displacement_m=travel,min_straight_lead_m=.015)
                    for name,point in (("start",points[0]),("end",points[-1]))}
            rule = dict(base,endpoints=ends,translation_limits_m=[[-shift]*3,[shift]*3])
            return _cable_clearance(routes,dict(clearance,routes={"harness":rule}))
        negative = check(-1,.0005,.0009)
        positive = check(1,.0005,.0009)
        sign = -1 if y<0 else 1
        rows.append(dict(y_mm=candidate["y_mm"],reserve_lower_g=candidate["reserve_g"],
                         lead_mm=round(1000*min(e["straight_lead_m"] for e in negative["endpoints"]),4),
                         negative_exit=negative["passes"],positive_exit=positive["passes"],
                         tight_connector=check(sign,.0005,.00075)["passes"],
                         tight_mount=check(sign,.0004,.00075)["passes"]))
    return dict(lead_mm=15,cone_deg=5,rows=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
