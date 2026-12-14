"""Compare side and corner projections on the drilled offset-grip flange."""
from itertools import product
import json
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data):
    from build123d import Circle, Pos, Rectangle

    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    block = next(r["block"] for r in read("drilled") if r["block"]["dimensions_m"][0] * 1000 == 10.2)
    load = read("static-loads")
    h,w,t = [1000*x for x in load["section_overrides_m"]["tool_flange"]]
    wall = Rectangle(h,w)-Rectangle(h-2*t,w-2*t)
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    results = []
    for y,z in ((14.,10.),(13.74,13.74)):
        holes = [dict(center_yz_m=[i*y/1000,j*z/1000],diameter_m=.003)
                 for i,j in product((-1,1),repeat=2)]
        case = dict(load,fixture_block=dict(block,through_holes_x=holes),payload_com_m=[-.104,.03555,-.00059])
        for error,over in ((0.,0.),(.3,.1),(.5,.1),(.7,.1)):
            report = drive_mount_gravity(bom,masses,poses,static_loads=case,
                        check_fixture_flange=True,hole_position_tolerance_yz_m=[error/1000]*2,
                        hole_diameter_oversize_m=over/1000)
            projection = report["static_holding"]["fixture_flange_projection"]
            # For the positive quadrant, moving inward on both axes
            # approaches the void. Moving outward approaches the perimeter.
            areas = []
            for u,v in product((-error,error),repeat=2):
                bore = Pos(y+u,z+v)*Circle((3+over)/2)
                areas.append(max(0.,bore.area-(bore & wall).area))
            if projection["passes"] != (max(areas)<1e-9):
                raise ValueError("CAD corner checks disagree with the signed margin")
            results.append(dict(center_yz_mm=[y,z],position_mm=error,oversize_mm=over,
                                max_outside_area_mm2=max(areas),passes=projection["passes"],
                                governing=projection["governing"]))
    return results


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
