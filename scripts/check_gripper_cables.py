"""Equal-length routing alternatives for a tool-fixed harness on the offset gripper."""
import json
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data,*,clearance=False,rounded=False):
    clearance = clearance or rounded
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    fixture = read("plate-limits")
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059],
                fixture_mass_kg=fixture["assembly_g"]/1000,fixture_com_m=fixture["com_m"],
                bolt_hardware=read("bolt-mass")["bolt_hardware"])
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    rows = []
    extra = {}
    offsets = [-.06,.06]
    if clearance:
        offsets = [sign*i/1000 for sign in (-1,1) for i in range(44,69)]
        extra["cable_clearance"] = dict(routes={"harness":dict(radius_m=.004,min_clearance_m=.002)},
            obstacles=[dict(name="housing",center_m=[.11,-.0065,0],dimensions_m=[.12,.097,.04]),
                       dict(name="rail",center_m=[.11,-.075,0],dimensions_m=[.12,.01,.04])])
    for density in ((.30,) if clearance else (.18,.30)):
        for y in offsets:
            points = [[.02,0,0],[.02,y,0],[.20,y,0],[.20,0,0]]
            harness = dict(name="harness",linear_density_kg_m=density,points_m=points)
            if rounded:
                harness["bend_radii_m"] = [.04,.04]
            r = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,cable_routes=[harness],**extra),
                                    size_static_payload=True,payload_com_tolerance_m=[.0004]*3)["static_holding"]
            cap = r["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
            witness = cap["upper_witnesses"][0]
            def torque(pose,axis):
                return r["poses"][pose]["joints"][axis]["components_nm"]["cables_nm"]
            if clearance:
                check = r["cable_clearance"]
                pair = check["governing_pair"]
                reserve = 1000*(cap["maximum_payload_kg"]-load["payload_kg"])
                rows.append(dict(y_mm=round(y*1000),obstacle=pair["obstacle"],
                                 margin_mm=1000*pair["margin_m"],reserve_g=reserve,
                                 limiting_joint=witness["joint"],limiting_pose=witness["pose"],
                                 passes=check["passes"] and reserve>=0))
                if rounded:
                    status = {p["status"] for p in check["pairs"]}
                    rows[-1].update(length_mm=r["cable_routes"]["total_length_m"]*1000,
                                    mass_g=r["cable_routes"]["total_mass_kg"]*1000,
                                    geometry="violation" if "violation" in status else
                                             ("clear" if check["passes"] else "inconclusive"))
                continue
            rows.append(dict(route=harness,mass_g=r["cable_routes"]["total_mass_kg"]*1000,
                             com_m=r["cable_routes"]["com_m"],limiting_joint=witness["joint"],
                             limiting_pose=witness["pose"],shoulder_nm=torque("extended","j2_shoulder"),
                             wrist_nm=torque("tilted","j6_tool_roll"),
                             reserve_g=1000*(cap["maximum_payload_kg"]-load["payload_kg"])))
    if clearance:
        if rounded:
            extra["bend_radii_m"] = harness["bend_radii_m"]
        return dict(payload_kg=load["payload_kg"],linear_density_kg_m=.30,**extra,rows=rows)
    return dict(payload_kg=load["payload_kg"],rows=rows)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clearance",action="store_true",help="Screen 50 lateral offsets against two tool-frame boxes")
    parser.add_argument("--rounded",action="store_true",help="Screen the same offsets with two 40 mm bends")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
