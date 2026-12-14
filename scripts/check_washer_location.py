"""Centered washer recesses on the corrected 101 mm plate, positive X face."""
import json
import math
from pathlib import Path

import numpy as np

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom
from scripts.check_plate_washers import export_stack


def study(data,step=None):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    stock = read("fastener-fit")["block"]
    correction = read("corrected-rotation")
    center = np.array(stock["center_m"])
    center[1:] -= correction["plate_bias_m"]
    washers = dict(face="+x",outer_diameter_m=.008,inner_diameter_m=.0032,
                   thickness_m=.0008,density_kg_m3=7850.)
    block = dict(stock,center_m=center.tolist(),dimensions_m=[.0102,.101,.036],washers_x=washers)
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059])
    poses,masses = read("mount-poses"),read("flex-masses")
    bom = read_bom(data/"offset-grip-flex-bom.csv")

    def evaluate(case,**kw):
        return drive_mount_gravity(bom,masses,poses,static_loads=dict(load,**case),
                    size_static_payload=True,payload_com_tolerance_m=[.0004]*3,**kw)["static_holding"]

    rows = []
    for offset in (.025,.045,.050,.060):
        spec = dict(plate_max_diameter_m=.0031,min_shank_diameter_m=.0024,
                    max_washer_offset_from_bore_m=offset/1000)
        fit = dict(correction["fit"],washer_seating_envelope=spec,
                   flange_rotation_range_rad=np.radians([-.4,.4]).tolist())
        r = evaluate(dict(fixture_block=block),fastener_fit=fit)
        w = r["fastener_fit"]["washer_seating_envelope"]["located_washer"]
        rows.append(dict(offset_mm=offset,edge_mm=w["minimum_edge_margin_m"]*1000,
                         inner_mm=w["minimum_inner_support_margin_m"]*1000,
                         neighbor_mm=w["minimum_pair_margin_m"]*1000,seated=w["passes"],
                         preserves_passage=w["preserves_plate_flange_passage"]))

    # The generic block describes uncut stock. Subtract the nominal pocket
    # annuli, then translate the four washer first moments into the recesses.
    design = r["fixture_block"]
    depth,diameter = .00030,.00806
    removed = 0.
    moments = design["mass_kg"]*np.array(design["com_m"])
    for hole in block["through_holes_x"]:
        dm = math.pi/4*(diameter**2-hole["diameter_m"]**2)*depth*block["density_kg_m3"]
        removed += dm
        moments -= dm*np.array([.0102-depth/2,*hole["center_yz_m"]])
    moments[0] -= depth*design["washers_x"]["total_mass_kg"]
    mass = design["mass_kg"]-removed
    com = (moments/mass).tolist()
    final = evaluate(dict(fixture_mass_kg=mass,fixture_com_m=com))
    cap = final["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
    if step is not None:
        export_stack(block,dict(design,mass_kg=mass,com_m=com),step,pocket_mm=(diameter*1000,depth*1000))
    return dict(pocket_diameter_m=diameter,depth_m=depth,removed_g=removed*1000,assembly_g=mass*1000,
                com_m=com,reserve_g=1000*(cap["maximum_payload_kg"]-load["payload_kg"]),rows=rows)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step",type=Path,help="Export and verify the pocketed plate and washers")
    print(json.dumps(study(Path("docs/physical_ai"),parser.parse_args().step),indent=2,allow_nan=False))
