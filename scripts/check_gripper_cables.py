"""Equal-length routing alternatives for a tool-fixed harness on the offset gripper."""
import json
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    fixture = read("plate-limits")
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059],
                fixture_mass_kg=fixture["assembly_g"]/1000,fixture_com_m=fixture["com_m"],
                bolt_hardware=read("bolt-mass")["bolt_hardware"])
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    rows = []
    for density in (.18,.30):
        for y in (-.06,.06):
            points = [[.02,0,0],[.02,y,0],[.20,y,0],[.20,0,0]]
            harness = dict(name="harness",linear_density_kg_m=density,points_m=points)
            r = drive_mount_gravity(bom,masses,poses,static_loads=dict(load,cable_routes=[harness]),
                                    size_static_payload=True,payload_com_tolerance_m=[.0004]*3)["static_holding"]
            cap = r["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
            witness = cap["upper_witnesses"][0]
            def torque(pose,axis):
                return r["poses"][pose]["joints"][axis]["components_nm"]["cables_nm"]
            rows.append(dict(route=harness,mass_g=r["cable_routes"]["total_mass_kg"]*1000,
                             com_m=r["cable_routes"]["com_m"],limiting_joint=witness["joint"],
                             limiting_pose=witness["pose"],shoulder_nm=torque("extended","j2_shoulder"),
                             wrist_nm=torque("tilted","j6_tool_roll"),
                             reserve_g=1000*(cap["maximum_payload_kg"]-load["payload_kg"])))
    return dict(payload_kg=load["payload_kg"],rows=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
