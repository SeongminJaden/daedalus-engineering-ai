"""Centered washer recesses on the corrected 101 mm plate, positive X face."""
import json
import math
from pathlib import Path

import numpy as np

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom
from scripts.check_plate_washers import export_stack


def study(data,step=None,*,tolerances=False,inner_limits=False,depth_study=False,plate_limits=False):
    depth_study = depth_study or plate_limits
    inner_limits = inner_limits or depth_study
    tolerances = tolerances or inner_limits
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
    candidates = (8.02,8.03,8.035,8.04,8.05,8.06) if tolerances else (.025,.045,.050,.060)
    if inner_limits:
        candidates = sorted((*candidates,8.025))
    if depth_study:
        candidates = (.25,.275,.285,.30,.325,.35)
    for value in candidates:
        diameter_mm = 8.025 if depth_study else value
        spec = dict(plate_max_diameter_m=.0031,min_shank_diameter_m=.0024)
        if tolerances:
            limits = [round((diameter_mm+d)/1000,9) for d in (-.01,.01)]
            spec["pocket"] = dict(pocket_diameter_limits_m=limits,
                                  washer_outer_diameter_limits_m=[.00799,.00801],
                                  max_pocket_offset_from_bore_m=.000015)
            if inner_limits:
                spec["pocket"]["washer_inner_diameter_limits_m"] = [.00318,.00322]
            if depth_study:
                spec["pocket"]["axial"] = dict(pocket_depth_limits_m=[round((value+d)/1000,9) for d in (-.025,.025)],
                                               washer_thickness_limits_m=[.00076,.00084],
                                               min_remaining_floor_m=.00985,min_washer_projection_m=.00045)
                if plate_limits:
                    spec["pocket"]["axial"]["plate_thickness_limits_m"] = [.01015,.01025]
        else:
            spec["max_washer_offset_from_bore_m"] = value/1000
        fit = dict(correction["fit"],washer_seating_envelope=spec,
                   flange_rotation_range_rad=np.radians([-.4,.4]).tolist())
        r = evaluate(dict(fixture_block=block),fastener_fit=fit)
        w = r["fastener_fit"]["washer_seating_envelope"]["pocket_washer" if tolerances else "located_washer"]
        row = dict(offset_mm=w["effective_washer_offset_m"]*1000 if tolerances else value,
                   edge_mm=w["minimum_edge_margin_m"]*1000,inner_mm=w["minimum_inner_support_margin_m"]*1000,
                   neighbor_mm=w["minimum_pair_margin_m"]*1000,seated=w["passes"],
                   preserves_passage=w["preserves_plate_flange_passage"])
        if tolerances:
            row.update(diameter_mm=diameter_mm,fit_mm=w["minimum_radial_fit_margin_m"]*1000)
        if depth_study:
            a = w["axial"]
            row.update(depth_mm=value,floor_mm=a["minimum_remaining_floor_m"]*1000,
                       projection_mm=a["minimum_washer_projection_m"]*1000,radial_passes=w["radial_passes"])
            if plate_limits:
                row["rear_to_top_mm"] = [a[f"rear_datum_to_washer_top_{k}_m"]*1000 for k in ("min","max")]
        rows.append(row)

    # The generic block describes uncut stock. Subtract the nominal pocket
    # annuli, then translate the four washer first moments into the recesses.
    design = r["fixture_block"]
    depth,diameter = .00030,.00806
    if depth_study:
        best = max((r for r in rows if r["seated"]),key=lambda r:r["depth_mm"])
        depth,diameter = best["depth_mm"]/1000,best["diameter_mm"]/1000
    elif tolerances:
        best = max(rows,key=lambda row:min(row["fit_mm"],row["inner_mm"]))
        diameter = best["diameter_mm"]/1000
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
    parser.add_argument("--tolerances",action="store_true",help="Compare six recess sizes with diameter tolerances")
    parser.add_argument("--inner-limits",action="store_true",help="Include pocket and OD tolerances plus 3.18 to 3.22 mm ID")
    parser.add_argument("--depth-study",action="store_true",help="Select deepest passing nominal recess at 8.025 mm diameter")
    parser.add_argument("--plate-limits",action="store_true",help="Repeat depth study at 10.15 to 10.25 mm stock thickness")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
