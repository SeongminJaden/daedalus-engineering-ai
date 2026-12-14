"""Maximum static payload at fixed placement error, with and without recentering."""
import json
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

from projects.manipulator.drive_mount_gravity import drive_mount_gravity, read_bom


def best_center(bias, cap, slopes, gradient, low, high, radius):
    # Variables are mass and the three first moments in kg mm. Enforce both
    # torque signs at every offset corner and keep each corner in the box.
    blocks = []
    bounds = []
    for signs in product((-1.,1.),repeat=3):
        a = np.column_stack((slopes+gradient@(radius*np.array(signs)),gradient))
        blocks.extend((a,-a))
        bounds.extend((cap-bias,cap+bias))
    blocks.extend((np.column_stack((low+radius,-np.eye(3))),
                   np.column_stack((radius-high,np.eye(3)))))
    bounds.extend((np.zeros(3),np.zeros(3)))
    lp = linprog([-1.,0,0,0],np.vstack(blocks),np.concatenate(bounds),
                 bounds=[(0,None)]+[(None,None)]*3)
    if not lp.success or lp.x[0]<=0:
        raise ValueError("No positive payload solution")
    return lp.x[0], lp.x[1:]/lp.x[0]


def study(data):
    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    poses, load = read("mount-poses"), read("static-loads")
    fixture = read("fixture")["studies"][0]["fixture"]
    low, high = [1000*np.asarray(fixture[k+"_tool_m"]) for k in ("minimum","maximum")]
    fixed = np.array([-104.,35.55,-.59])
    results = []
    for variant in ("flex","plus"):
        bom = read_bom(data / f"offset-grip-{variant}-bom.csv")
        masses = read(variant+"-masses")

        def run(point,mass,**kwargs):
            loads = dict(load,payload_kg=float(mass),payload_com_m=(point/1000).tolist())
            return drive_mount_gravity(bom,masses,poses,static_loads=loads,**kwargs)["static_holding"]

        def forward(point,mass):
            rows = [j for pose in run(point,mass)["poses"].values() for j in pose["joints"].values()]
            return (np.array([j["signed_holding_nm"] for j in rows]),
                    np.array([min(j["gearbox_output_rating_nm"],j["blocked_motor_continuous_output_nm"]) for j in rows]))

        bias,cap = forward(np.zeros(3),0)
        unit,_ = forward(np.zeros(3),1)
        gradient = np.column_stack([(forward(v,1)[0]-unit)/100 for v in 100*np.eye(3)])
        for radius in (.2,.3,.35,.4):
            mass,center = best_center(bias,cap,unit-bias,gradient,low,high,radius)
            for mode,point in (("fixed",fixed),("optimized",center)):
                if np.any(point-radius < low-1e-8) or np.any(point+radius > high+1e-8):
                    raise ValueError("Outside fixture")
                r = run(point,load["payload_kg"],size_static_payload=True,
                        payload_com_tolerance_m=[radius/1000]*3)
                q = r["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
                maximum = q["maximum_payload_kg"]
                if mode=="optimized":
                    np.testing.assert_allclose(maximum,mass,atol=1e-8,rtol=0)
                results.append(dict(bom=variant,mode=mode,center_mm=point.tolist(),
                                    half_width_mm=radius,maximum_kg=maximum,
                                    reserve_g=1000*(maximum-load["payload_kg"]),
                                    witnesses=q["upper_witnesses"]))
    return results


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
