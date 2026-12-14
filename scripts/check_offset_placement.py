"""Compare fixture-limited placement tolerance with free and constrained centers."""
import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from projects.manipulator.drive_mount_gravity import drive_mount_gravity, read_bom


def optimize(gradients, slack, directions):
    # Variables in mm. Every signed torque or fixture inequality must hold
    # at all eight corners of a cube translated along the allowed directions.
    corners = np.asarray(list(product((-1.,1.), repeat=3)))
    a = np.vstack([np.column_stack((gradients @ directions, gradients @ c)) for c in corners])
    n = directions.shape[1]
    lp = linprog([0]*n+[-1],a,np.tile(slack,len(corners)),
                 bounds=[(None,None)]*n+[(0,None)])
    if not lp.success:
        raise ValueError(lp.message)
    return directions @ lp.x[:-1], lp.x[-1]


def study(data):
    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    poses,load = read("mount-poses"),read("static-loads")
    box = read("fixture")["studies"][0]["fixture"]
    low,high = [1000*np.asarray(box[k+"_tool_m"]) for k in ("minimum","maximum")]
    center = np.array([-104.,35.4,0.])
    direction = np.array([-285.,-64.,0.])
    unit = direction/np.linalg.norm(direction)
    results = []
    for variant in ("flex","plus"):
        bom = read_bom(data / f"offset-grip-{variant}-bom.csv")
        masses = read(variant+"-masses")

        def forward(point):
            r = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,payload_com_m=(point/1000).tolist()))
            rows = [j for pose in r["static_holding"]["poses"].values() for j in pose["joints"].values()]
            tau = np.array([j["signed_holding_nm"] for j in rows])
            caps = np.array([min(j["gearbox_output_rating_nm"],j["blocked_motor_continuous_output_nm"]) for j in rows])
            return np.r_[caps-tau,caps+tau,high-point,point-low]

        slack = forward(center)
        gradients = np.column_stack([(slack-forward(center+v)) for v in np.eye(3)])
        for name,directions in [("fixed",np.empty((3,0))),("line",unit[:,None]),("yz",np.eye(3)[:,1:]),("free",np.eye(3))]:
            shift,t = optimize(gradients,slack,directions)
            point = center+shift
            def passes(radius):
                return all(np.min(forward(point+np.asarray(c)*radius))>=0
                           for c in product((-1.,1.),repeat=3))
            if not passes(t-1e-6) or passes(t+1e-6):
                raise ValueError("Forward corner check disagrees with linear program")
            def robust(radius):
                r = drive_mount_gravity(bom,masses,poses,
                        static_loads=dict(load,payload_com_m=(point/1000).tolist()),
                        size_payload_com_direction=direction.tolist(),
                        payload_com_box_m=(np.r_[low,high]/1000).tolist(),
                        payload_com_tolerance_m=[float(radius/1000)]*3)
                study = r["static_holding"]["payload_com_direction_capacity"]["placement_tolerance"]
                q = study["fixture_box"]["continuous_proxy"]
                return q["status"]=="feasible" and q["minimum_distance_m"] <= 0 <= q["maximum_distance_m"]
            if not robust(t-1e-6) or robust(t+1e-6):
                raise ValueError("Directional center test disagrees with corner replay")
            results.append(dict(bom=variant,mode=name,center_mm=point.tolist(),half_width_mm=t))
    return results


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
