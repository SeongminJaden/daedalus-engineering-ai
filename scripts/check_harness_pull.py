"""Static tool-frame load from an external tether at a harness clamp."""
import json
from itertools import product
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data,*,frames=False):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    fixture,install = read("plate-limits"),read("installation")
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059],
                fixture_mass_kg=fixture["assembly_g"]/1000,fixture_com_m=fixture["com_m"],
                bolt_hardware=read("bolt-mass")["bolt_hardware"])
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    limits = install["cable_clearance"]["routes"]["harness"]["translation_limits_m"]
    routes = read("connectors")["rows"]
    rows = []
    for side in ("negative_exit","positive_exit"):
        candidate = max((r for r in routes if r[side]),key=lambda r:r["reserve_lower_g"])
        y = candidate["y_mm"]/1000
        probe = (-.860,-.859) if y<0 else (.043,.044)
        tests = [(f,"tool") for f in sorted((-1.,-.5,-.1,0.,.1,.5,1.,*probe))]
        if frames:
            tests = list(product((-.5,-.1,.06,.1,.5),("tool","world")))
        for force,frame in tests:
            cases = []
            for shift in product(*zip(*limits)):
                def moved(point):
                    return [x+d for x,d in zip(point,shift)]
                cable = dict(name="harness",linear_density_kg_m=install["linear_density_kg_m"],
                             bend_radii_m=install["bend_radii_m"],
                             points_m=list(map(moved,[[.02,0,0],[.02,y,0],[.20,y,0],[.20,0,0]])))
                pull = dict(name="tether",point_m=moved([.11,y,0]),force_n=[0,0,force],force_frame=frame)
                trial = dict(load,cable_routes=[cable])
                if force:
                    trial["external_point_forces"] = [pull]
                result = drive_mount_gravity(bom,masses,poses,static_loads=trial,size_static_payload=True,
                                             payload_com_tolerance_m=[.0004]*3)["static_holding"]
                cap = result["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
                w = cap["upper_witnesses"][0]
                wrist = result["poses"]["tilted"]["joints"]["j6_tool_roll"]["components_nm"]
                cases.append(dict(y_mm=candidate["y_mm"],force_z_n=force,shift_m=shift,
                                  wrist_reaction_nm=wrist.get("external_forces_nm",0),
                                  joint=w["joint"],pose=w["pose"],
                                  reserve_g=1000*(cap["maximum_payload_kg"]-load["payload_kg"])))
            rows.append(min(cases,key=lambda r:r["reserve_g"]))
            if frames:
                rows[-1].update(force_frame=frame,maximum_corner_reserve_g=max(r["reserve_g"] for r in cases))
    return dict(payload_kg=load["payload_kg"],rows=rows)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames",action="store_true",help="Compare tool-following and world-fixed Z forces")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
