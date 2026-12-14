"""Find the relative rotation budget for the offset-grip hole patterns."""
import json
import math
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from projects.manipulator.drive_mount_gravity import _fastener_fit


def study(data):
    rows = []
    for layout in ("drilled","flat-side"):
        cases = json.loads((data/f"offset-grip-{layout}.json").read_text())
        block = next(r["block"] for r in cases if math.isclose(r["block"]["dimensions_m"][0],.0102))
        holes = block["through_holes_x"]
        centers = [h["center_yz_m"] for h in holes]
        for diameter in (2.95,3.):
            for position in (.10,.15):
                spec = dict(shank_diameter_m=.0025,plate_min_diameter_m=diameter/1000,
                            flange_min_diameter_m=diameter/1000,flange_centers_yz_m=centers,
                            plate_position_tolerance_yz_m=[position/1000]*2,
                            flange_position_tolerance_yz_m=[position/1000]*2)

                def margin(degrees):
                    angle = math.radians(degrees)
                    fit = _fastener_fit(holes,dict(spec,flange_rotation_range_rad=[-angle,angle]))
                    return 1000*fit["minimum_radial_headroom_m"]

                limit = brentq(margin,0.,2.)
                if not margin(limit-1e-6)>0>margin(limit+1e-6):
                    raise ValueError("Failed to bracket rotation limit")
                # Independent complex rotation at 4,001 points. Absolute
                # coordinate gaps grow by the sum of the two tolerance boxes.
                points = 1000*np.array([complex(*p) for p in centers])
                theta = np.linspace(-math.radians(limit),math.radians(limit),4001)
                shift = np.expm1(1j*theta[:,None])*points
                separation = np.hypot(abs(shift.real)+2*position,abs(shift.imag)+2*position)
                np.testing.assert_allclose(separation.max(),diameter-2.5,rtol=0,atol=1e-9)
                rows.append(dict(layout=layout,minimum_bore_mm=diameter,position_mm=position,
                                 rotation_half_width_deg=limit,margin_at_zero_mm=margin(0.),
                                 margin_at_point_one_deg_mm=margin(.1)))
    return dict(shank_mm=2.5,rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
