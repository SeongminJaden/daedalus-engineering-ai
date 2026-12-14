"""Counterweight planform, head clearance and static reserve after alignment."""
import json
from pathlib import Path

import numpy as np

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def plate_solid(block):
    import build123d as cad

    center = np.array(block["center_m"])*1000
    dims = np.array(block["dimensions_m"])*1000
    solid = cad.Pos(*center)*cad.Box(*dims)
    for hole in block["through_holes_x"]:
        cutter = cad.Cylinder(hole["diameter_m"]*500,dims[0]+2,rotation=(0,90,0))
        solid -= cad.Pos(center[0],*(np.array(hole["center_yz_m"])*1000))*cutter
    return solid


def export_plate(block,expected,step):
    import build123d as cad

    if step.exists():
        raise FileExistsError(step)
    solid = plate_solid(block)
    cad.export_step(solid,str(step))
    replay = cad.import_step(str(step))
    if len(replay.solids())!=1:
        raise ValueError("Expected one plate")
    np.testing.assert_allclose(replay.volume*1e-9,expected["volume_m3"],rtol=1e-9,atol=0)
    np.testing.assert_allclose(tuple(replay.center(cad.CenterOf.MASS)),np.array(expected["com_m"])*1000,
                               atol=1e-8,rtol=0)


def study(data,step=None):
    from build123d import Circle, Pos, Rectangle

    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    block = read("fastener-fit")["block"]
    case = read("corrected-rotation")
    spec = case["fit"]
    shift = -np.array(case["plate_bias_m"])
    centers = np.array(spec["flange_centers_yz_m"])
    holes = [dict(center_yz_m=p,diameter_m=.003) for p in (centers-shift).tolist()]
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059])
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    rows = []
    for length in (100.,101.):
        stock = dict(block,dimensions_m=[.0102,length/1000,.036],through_holes_x=holes)
        center = np.array(stock["center_m"])
        center[1:] += shift
        moved = dict(stock,center_m=center.tolist(),through_holes_x=block["through_holes_x"])
        gravity = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,fixture_block=moved),
                    size_static_payload=True,payload_com_tolerance_m=[.0004]*3)["static_holding"]
        if length==101 and step is not None:
            export_plate(moved,gravity["fixture_block"],step)
        capacity = gravity["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
        plate = Pos(*(1000*center[1:]))*Rectangle(length,36)
        for diameter in (6.,7.5,7.6,8.):
            head = dict(max_head_diameter_m=diameter/1000,plate_max_diameter_m=.0031,
                        min_shank_diameter_m=.0024)
            fit = dict(spec,fixed_plate_shift_yz_m=shift.tolist(),
                       flange_rotation_range_rad=np.radians([-.4,.4]).tolist(),head_envelope=head)
            result = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,fixture_block=stock),
                    fastener_fit=fit,check_plate_footprint=True,flange_outer_radius_m=.008)
            check = result["static_holding"]["fastener_fit"]
            env = check["head_envelope"]
            # At zero rotation both patterns can shift +0.1 mm in Y.
            # A 2.4 mm shank in two 3.1 mm bores can then move another 0.35 mm.
            disk = Pos(14.45,7)*Circle(diameter/2)
            outside = max(0.,disk.area-(disk & plate).area)
            if (outside<1e-8)!=(env["minimum_edge_margin_m"]>=0):
                raise ValueError("CAD overhang mismatch")
            np.testing.assert_allclose(1000*env["minimum_pair_margin_m"],14-2*.45-diameter,atol=1e-10)
            rows.append(dict(length_mm=length,head_mm=diameter,edge_mm=1000*env["minimum_edge_margin_m"],
                        pair_mm=1000*env["minimum_pair_margin_m"],overhang_mm2=outside,
                        passage=check["fixed_plate_correction"]["passes"],
                        coverage=check["plate_footprint"]["fixed_plate_correction"]["passes"],
                        plate_mass_g=1000*gravity["fixture_block"]["mass_kg"],
                        reserve_g=1000*(capacity["maximum_payload_kg"]-load["payload_kg"])))
    return rows


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=Path,help="Export the corrected 101 mm plate in tool coordinates")
    print(json.dumps(study(Path("docs/physical_ai"),parser.parse_args().step),indent=2,allow_nan=False))
