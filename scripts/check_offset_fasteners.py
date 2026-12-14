"""Compare flange wall containment with free shank passage for the flat-side plate."""
from itertools import product
import json
import math
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data):
    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    block = next(row["block"] for row in read("flat-side")
                 if math.isclose(row["block"]["dimensions_m"][0],.0102))
    load = dict(read("static-loads"),fixture_block=block,payload_com_m=[-.104,.03555,-.00059])
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    centers = [hole["center_yz_m"] for hole in block["through_holes_x"]]
    rows = []
    for minimum in (3.,2.95):
        for plate,flange in ((.10,.20),(.15,.15),(.16,.16),(.17,.17),(.18,.18),(.30,.30)):
            spec = dict(shank_diameter_m=.0025,plate_min_diameter_m=minimum/1000,
                        flange_min_diameter_m=minimum/1000,flange_centers_yz_m=centers,
                        plate_position_tolerance_yz_m=[plate/1000]*2,
                        flange_position_tolerance_yz_m=[flange/1000]*2)
            r = drive_mount_gravity(bom,masses,poses,static_loads=load,fastener_fit=spec,
                                    check_fixture_flange=True,flange_outer_radius_m=.008,
                                    flange_inner_radius_m=.004,hole_diameter_oversize_m=.0001,
                                    hole_position_tolerance_yz_m=spec["flange_position_tolerance_yz_m"])
            fit = r["static_holding"]["fastener_fit"]
            projection = r["static_holding"]["fixture_flange_projection"]
            # Equal minimum diameters make the midpoint optimal. Enumerate
            # all independent extremes for both bores in each of four pairs.
            gaps = []
            for y,z in centers:
                for a,b,c,d in product((-1,1),repeat=4):
                    p = (1000*y+a*plate,1000*z+b*plate)
                    f = (1000*y+c*flange,1000*z+d*flange)
                    midpoint = tuple((u+v)/2 for u,v in zip(p,f))
                    gaps.append((minimum-2.5)/2-max(math.dist(midpoint,x) for x in (p,f)))
            if not math.isclose(min(gaps),1000*fit["minimum_radial_headroom_m"],abs_tol=1e-10):
                raise ValueError("Midpoint clearance mismatch")
            rows.append(dict(minimum_diameter_mm=minimum,plate_error_mm=plate,flange_error_mm=flange,
                             wall_margin_mm=1000*min(v["minimum_m"] for v in projection["governing"].values()),
                             radial_headroom_mm=1000*fit["minimum_radial_headroom_m"],passes=fit["passes"]))
    return dict(block=block,shank_mm=2.5,maximum_flange_bore_mm=3.1,rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
