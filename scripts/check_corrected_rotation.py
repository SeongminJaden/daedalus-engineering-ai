"""Rotation tolerance after a fixed correction of the offset-grip plate."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from projects.manipulator.drive_mount_gravity import _fastener_fit


def study(data):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    block = read("fastener-fit")["block"]
    centers = np.array([h["center_yz_m"] for h in block["through_holes_x"]])
    bias = np.array([-.00025,-.00015])
    plate = centers+bias
    holes = [dict(center_yz_m=p,diameter_m=.003) for p in plate.tolist()]
    spec = dict(shank_diameter_m=.0025,plate_min_diameter_m=.00295,
                flange_min_diameter_m=.00295,flange_centers_yz_m=centers.tolist(),
                plate_position_tolerance_yz_m=[.0001]*2,flange_position_tolerance_yz_m=[.0001]*2)
    rows = []
    for case in read("plate-translation"):
        if case["bom"]!="flex" or not case["shifted_passes"]:
            continue
        shift = np.array(case["shift_mm"])/1000
        moved = [dict(center_yz_m=p,diameter_m=.003) for p in (plate+shift).tolist()]

        def margin(deg):
            angles = np.radians([-deg,deg]).tolist()
            params = dict(spec,flange_rotation_range_rad=angles)
            out = _fastener_fit(holes,dict(params,fixed_plate_shift_yz_m=shift.tolist()))
            fixed = out["fixed_plate_correction"]
            replay = _fastener_fit(moved,params)
            np.testing.assert_allclose(fixed["minimum_radial_headroom_m"],
                                       replay["minimum_radial_headroom_m"],rtol=0,atol=1e-12)
            return 1000*fixed["minimum_radial_headroom_m"]

        limit = brentq(margin,0,1)
        if not margin(limit-1e-6)>0>margin(limit+1e-6):
            raise ValueError("Could not bracket correction limit")
        angles = np.linspace(-np.radians(limit),np.radians(limit),4001)
        delta = np.exp(1j*angles[:,None])*np.array([complex(*p) for p in centers])
        delta -= np.array([complex(*p) for p in plate+shift])
        gaps = np.hypot(abs(delta.real)+.0002,abs(delta.imag)+.0002)
        np.testing.assert_allclose(gaps.max(),.00045,atol=1e-12,rtol=0)
        rows.append(dict(shift_mm=case["shift_mm"],limit_deg=limit,
                         radial_headroom_mm=[margin(a) for a in (0,.25,.4,.6)]))
    return dict(fit=spec,plate_bias_m=bias.tolist(),half_angles_deg=[0,.25,.4,.6],rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
