"""Compare side and corner projections on the drilled offset-grip flange."""
from itertools import product
import json
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data,*,rounded=False):
    from build123d import Circle, Pos, Rectangle, RectangleRounded

    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    block = next(r["block"] for r in read("drilled") if r["block"]["dimensions_m"][0] * 1000 == 10.2)
    load = read("static-loads")
    h,w,t = [1000*x for x in load["section_overrides_m"]["tool_flange"]]
    def profile(y,z,r):
        return RectangleRounded(y,z,r) if r else Rectangle(y,z)

    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    results = []
    cases = [(0.,0.,y,z) for y,z in ((14.,10.),(13.74,13.74))]
    if rounded:
        cases = [(r,r-t,y,z) for r in (4.,6.,8.)
                 for y,z in ((13.74,13.74),(14.,10.),(14.,7.))]
    for ro,ri,y,z in cases:
        wall = profile(h,w,ro)-profile(h-2*t,w-2*t,ri)
        holes = [dict(center_yz_m=[i*y/1000,j*z/1000],diameter_m=.003)
                 for i,j in product((-1,1),repeat=2)]
        case = dict(load,fixture_block=dict(block,through_holes_x=holes),payload_com_m=[-.104,.03555,-.00059])
        tolerances = [(0.,0.),(.3,.1),(.5,.1)]
        if not rounded:
            tolerances.append((.7,.1))
        for error,over in tolerances:
            report = drive_mount_gravity(bom,masses,poses,static_loads=case,
                        check_fixture_flange=True,hole_position_tolerance_yz_m=[error/1000]*2,
                        hole_diameter_oversize_m=over/1000,flange_outer_radius_m=ro/1000,
                        flange_inner_radius_m=ri/1000)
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
            if rounded:
                results[-1].update(outer_radius_mm=ro,inner_radius_mm=ri)
    return results


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rounded",action="store_true",help="Sweep concentric flange corner radii")
    print(json.dumps(study(Path("docs/physical_ai"),rounded=parser.parse_args().rounded),indent=2,allow_nan=False))
