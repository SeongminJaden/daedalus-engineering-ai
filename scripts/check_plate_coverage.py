"""Replay the corrected plate against a rotating flange and four nominal stock poses."""
import json
from pathlib import Path

import numpy as np

from core.assembly import forward_kinematics
from geometry.cad_export.assembly import _place
from geometry.cad_export.hollow_rect import build_solid
from geometry.cad_export.kernel import require_kernel
from projects.manipulator.drive_mount_gravity import _arm_and_parts, drive_mount_gravity, read_bom
from projects.manipulator.stock_clearance import _measure


def study(data):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    kernel = require_kernel()
    if kernel.name != "build123d":
        raise ValueError("This example requires build123d")
    cad = kernel.module
    block = read("fastener-fit")["block"]
    rotation = read("corrected-rotation")
    fit = rotation["fit"]
    centers = np.array(fit["flange_centers_yz_m"])+rotation["plate_bias_m"]
    holes = [dict(center_yz_m=v,diameter_m=.003) for v in centers.tolist()]
    poses,masses = read("mount-poses"),read("flex-masses")
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059])
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    arm,_,_ = _arm_and_parts(bom,load["section_overrides_m"])
    stock = {}
    for link in arm.links:
        if link.name=="tool_flange":
            continue
        s = link.genome.section
        stock[link.name] = build_solid(link.length_m,s.outer_width_m,s.outer_height_m,
                                      s.wall_thickness_m,kernel,link_frame=True)
    placed = {}
    for label,q in poses.items():
        fk = forward_kinematics(arm,np.array(q))
        placed[label] = {k:_place(v,np.linalg.inv(fk.tool)@fk.link_transforms[k],kernel).wrapped
                         for k,v in stock.items()}
    rows = []
    for width in (36.,32.6,32.4):
        dims = [10.2,100.,width]
        recipe = dict(block,dimensions_m=[d/1000 for d in dims],through_holes_x=holes)
        for record in rotation["rows"]:
            shift = np.array(record["shift_mm"])/1000
            spec = dict(fit,fixed_plate_shift_yz_m=shift.tolist(),flange_rotation_range_rad=np.radians([-.4,.4]).tolist())
            holding = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,fixture_block=recipe),
                     fastener_fit=spec,check_plate_footprint=True,flange_outer_radius_m=.008)["static_holding"]
            report = holding["fastener_fit"]
            coverage = report["plate_footprint"]["fixed_plate_correction"]
            center = np.array(block["center_m"])
            center[1:] += shift
            footprint = cad.Pos(*(1000*center[1:]))*cad.Rectangle(100.,width)
            flange = cad.RectangleRounded(32,32,8,rotation=.4)
            uncovered = max(0.,flange.area-(footprint & flange).area)
            if (uncovered<1e-9)!=coverage["passes"]:
                raise ValueError("CAD footprint mismatch")
            # Use the uncut plate as a conservative clearance envelope.
            tf = np.eye(4)
            tf[:3,3] = center
            plate = _place(cad.Box(*dims),tf,kernel).wrapped
            gaps = {label:1000*min(_measure(plate,s)["distance_m"] for s in solids.values())
                    for label,solids in placed.items()}
            shifted_holes = [dict(center_yz_m=p,diameter_m=.003) for p in (centers+shift).tolist()]
            moved = dict(recipe,center_m=center.tolist(),through_holes_x=shifted_holes)
            result = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,fixture_block=moved),
                         size_static_payload=True,payload_com_tolerance_m=[.0004]*3)
            limit = result["static_holding"]["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
            reserve = 1000*(limit["maximum_payload_kg"]-load["payload_kg"])
            rows.append(dict(reserve_g=reserve,width_mm=width,shift_mm=record["shift_mm"],
                       fastener_pass=report["fixed_plate_correction"]["passes"],
                       baseline_mm=1000*report["plate_footprint"]["baseline"]["minimum_margin_m"],
                       corrected_mm=1000*coverage["minimum_margin_m"],uncovered_mm2=uncovered,
                       nominal_stock_gaps_mm=gaps))
    return rows


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
