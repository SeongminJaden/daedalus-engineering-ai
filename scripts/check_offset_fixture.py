"""Local fixture cube against nominal arm stock in four offset-grip poses."""
import json
from pathlib import Path

import numpy as np

from core.assembly import forward_kinematics
from geometry.cad_export.assembly import _place
from geometry.cad_export.hollow_rect import build_solid
from geometry.cad_export.kernel import require_kernel
from projects.manipulator.drive_mount_gravity import _arm_and_parts, drive_mount_gravity, read_bom
from projects.manipulator.stock_clearance import _measure


def block_study(kernel,load,bills,read,poses,posed,flange,pattern=None,step=None):
    results = []
    cases = ((0.,10.),(-11.,10.),(-32.,10.),(-35.,10.),(-32.,9.9),(-32.,10.1))
    if pattern:
        cases = [(-32.,t) for t in (9.9,10.,10.1,10.2,10.3)]
    for y,thickness in cases:
        dimensions = [thickness,100.,36.]
        block = dict(dimensions_m=[d/1000 for d in dimensions],
                     center_m=[thickness/2000,y/1000,0.],density_kg_m3=2700.)
        solid = kernel.module.Box(*dimensions)
        if pattern:
            holes = []
            dy,dz = pattern
            for u in (-dy,dy):
                for v in (-dz,dz):
                    cutter = kernel.module.Cylinder(1.5,thickness+2,rotation=(0,90,0))
                    solid = solid - kernel.module.Pos(0,u-y,v)*cutter
                    holes.append(dict(center_yz_m=[u/1000,v/1000],diameter_m=.003))
            block["through_holes_x"] = holes
        transform = np.eye(4)
        transform[:3,3] = block["center_m"]
        placed = _place(solid,transform,kernel)
        if step is not None and thickness == 10.2:
            if step.exists():
                raise FileExistsError(step)
            kernel.module.export_step(placed,str(step))
            replay = kernel.module.import_step(str(step))
            if len(replay.solids()) != 1:
                raise ValueError("Expected one plate solid")
            np.testing.assert_allclose(replay.volume,solid.volume,rtol=1e-9)
            np.testing.assert_allclose(tuple(replay.center(kernel.module.CenterOf.MASS)),
                                       tuple(placed.center(kernel.module.CenterOf.MASS)),atol=1e-8,rtol=0)
        plate = placed.wrapped
        gap = {}
        for label,solids in posed.items():
            contact = _measure(plate,solids["tool_flange"])
            if contact["status"] != "within_contact_tolerance":
                raise ValueError("Expected flush flange contact")
            pairs = [(k,_measure(plate,v)["distance_m"]) for k,v in solids.items() if k!="tool_flange"]
            k,d = min(pairs,key=lambda pair:pair[1])
            gap[label] = dict(link=k,gap_mm=d*1000)
        # The plate is flush and axis-aligned in tool coordinates.
        margins = [dimensions[1]/2-abs(y)-500*flange.outer_width_m,
                   dimensions[2]/2-500*flange.outer_height_m]
        rows = []
        for variant,bom in bills.items():
            case = dict(load,fixture_block=block,payload_com_m=[-.104,.03555,-.00059])
            for radius in (.0003,.0004):
                r = drive_mount_gravity(bom,read(variant+"-masses"),poses,static_loads=case,
                                        size_static_payload=True,payload_com_tolerance_m=[radius]*3)
                holding = r["static_holding"]
                mass = holding["fixture_block"]["mass_kg"]
                np.testing.assert_allclose(mass,solid.volume*1e-9*block["density_kg_m3"],rtol=1e-10)
                if pattern:
                    centroid = holding["fixture_block"]["com_m"]
                    measured = np.array(tuple(solid.center(kernel.module.CenterOf.MASS)))/1000 + block["center_m"]
                    np.testing.assert_allclose(centroid,measured,atol=1e-10,rtol=0)
                q = holding["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
                rows.append(dict(bom=variant,radius_m=radius,maximum_kg=q["maximum_payload_kg"],
                                 reserve_g=1000*(q["maximum_payload_kg"]-load["payload_kg"]),
                                 joint=q["upper_witnesses"][0]["joint"]))
        results.append(dict(block=block,mass_kg=mass,edge_margins_yz_mm=margins,
                            nonflange_clearance=gap,loads=rows))
        if pattern:
            results[-1]["com_m"] = centroid
    return results


def study(data,*,block=False,drilled=False,step=None,corner=False,flat_side=False):
    pattern = (14.,7.) if flat_side else (13.74,13.74) if corner else (14.,10.) if drilled else None
    if step is not None and not pattern:
        raise ValueError("STEP export requires --drilled, --corner or --flat-side")
    def read(key):
        return json.loads((data / f"offset-grip-{key}.json").read_text())

    kernel = require_kernel()
    if kernel.name != "build123d":
        raise ValueError("This CAD example requires build123d")
    load, poses = read("static-loads"), read("mount-poses")
    bills = {k: read_bom(data / f"offset-grip-{k}-bom.csv") for k in ("flex","plus")}
    arm, _, geometry = _arm_and_parts(bills["flex"], load["section_overrides_m"])
    if _arm_and_parts(bills["plus"], load["section_overrides_m"])[2] != geometry:
        raise ValueError("Expected common stock")
    pitch = arm.link("wrist_pitch_body").genome.section
    stock = {}
    for link in arm.links:
        s = link.genome.section
        stock[link.name] = build_solid(link.length_m,s.outer_width_m,s.outer_height_m,
                                      s.wall_thickness_m,kernel,link_frame=True)
    widths, checks, posed = {}, [], {}
    for label, q in poses.items():
        fk = forward_kinematics(arm, np.asarray(q))
        frames = {k: np.linalg.inv(fk.tool) @ v for k,v in fk.link_transforms.items()}
        wrist = frames["wrist_pitch_body"]
        if not np.allclose(wrist[:3,0],[1,0,0]):
            raise ValueError("Expected wrist parallel to tool x")
        widths[label] = float(wrist[1,3]+abs(wrist[1,1:3]) @
                              [pitch.outer_width_m/2,pitch.outer_height_m/2])
        solids = {k:_place(v,frames[k],kernel).wrapped for k,v in stock.items()}
        if block or pattern:
            posed[label] = solids
            continue
        for y in (.023,.0354):
            center = [-.104,y,0.]
            transform = np.eye(4)
            transform[:3,3] = center
            probe = _place(kernel.module.Box(10,10,10),transform,kernel).wrapped
            pairs = [dict(link=k,**_measure(probe,v)) for k,v in solids.items()]
            closest = min(pairs,key=lambda p:p["distance_m"])
            closest["witness_tool_m"] = closest.pop("witness_world_m")
            checks.append(dict(pose=label,center_m=center,closest=closest))
    if block or pattern:
        return block_study(kernel,load,bills,read,poses,posed,arm.link("tool_flange").genome.section,pattern,step)
    results = []
    for name,bom in bills.items():
        for direction in ([-3,-1,0],[-285,-64,0]):
            for side in (.010,.020):
                box = [-.110,max(widths.values())+side/2+.002,-.001,-.098,.050,.001]
                r = drive_mount_gravity(bom,read(name+"-masses"),poses,static_loads=load,
                                        size_payload_com_direction=direction,payload_com_box_m=box)
                fixture = r["static_holding"]["payload_com_direction_capacity"]["fixture_box"]
                results.append(dict(bom=name,direction=direction,side_m=side,fixture=fixture))
    return dict(wrist_y_max_m=widths,probe_side_m=.010,checks=checks,studies=results)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=Path,help="Export and recheck the 10.2 mm drilled plate in tool coordinates")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--flat-side",action="store_true",help="Use the 28 by 14 mm pattern on the flat sides")
    group.add_argument("--corner",action="store_true",help="Use the 27.48 mm square flange pattern")
    group.add_argument("--drilled",action="store_true",help="Compare four through holes with the solid stock")
    group.add_argument("--block",action="store_true",help="Check a flush counterweight against nominal stock")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
