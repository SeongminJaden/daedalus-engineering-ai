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


def study(data):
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
    widths, checks = {}, []
    for label, q in poses.items():
        fk = forward_kinematics(arm, np.asarray(q))
        frames = {k: np.linalg.inv(fk.tool) @ v for k,v in fk.link_transforms.items()}
        wrist = frames["wrist_pitch_body"]
        if not np.allclose(wrist[:3,0],[1,0,0]):
            raise ValueError("Expected wrist parallel to tool x")
        widths[label] = float(wrist[1,3]+abs(wrist[1,1:3]) @
                              [pitch.outer_width_m/2,pitch.outer_height_m/2])
        solids = {k:_place(v,frames[k],kernel).wrapped for k,v in stock.items()}
        for y in (.023,.0354):
            center = [-.104,y,0.]
            transform = np.eye(4)
            transform[:3,3] = center
            probe = _place(kernel.module.Box(10,10,10),transform,kernel).wrapped
            pairs = [dict(link=k,**_measure(probe,v)) for k,v in solids.items()]
            closest = min(pairs,key=lambda p:p["distance_m"])
            closest["witness_tool_m"] = closest.pop("witness_world_m")
            checks.append(dict(pose=label,center_m=center,closest=closest))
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
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
