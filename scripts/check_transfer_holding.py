"""Compare static drive margins at the stops and along the offset-grip transfer."""
import json
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity, read_bom


def study(data):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    fixture, install = read("plate-limits"), read("installation")
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses, masses = read("mount-poses"), read("flex-masses")
    y = -.063335
    cable = dict(name="harness",linear_density_kg_m=install["linear_density_kg_m"],
                 bend_radii_m=install["bend_radii_m"],points_m=[[.02,0,0],[.02,y,0],[.20,y,0],[.20,0,0]])
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059],
                fixture_mass_kg=fixture["assembly_g"]/1000,fixture_com_m=fixture["com_m"],
                bolt_hardware=read("bolt-mass")["bolt_hardware"],cable_routes=[cable])
    rows = []
    for route, anchor, rest in [
        (["extended","folded","primary","tilted","extended"], [.60,.20,.25], .50),
        (["folded","tilted"], [.20,0,-.20], .35),
        (["folded","primary","tilted"], [.20,0,-.20], .35),
        (["folded","primary","tilted"], [.20,0,-.20], .37),
    ]:
        lead = dict(name="lead",point_m=[.11,y,0],anchor_world_m=anchor,
                    rest_length_m=rest,stiffness_n_m=.5,max_extension_m=.15,max_tension_n=.08)
        for intervals in (1,40,80):
            spec = dict(waypoints=route,intervals_per_segment=intervals)
            trial = dict(load,spring_tethers=[lead],static_holding_path=spec,spring_tether_path=spec)
            result = drive_mount_gravity(bom,masses,poses,static_loads=trial)["static_holding"]
            rows.append(dict(payload_kg=trial["payload_kg"],lead=lead,spring_peak=result["spring_tether_path"]["tethers"]["lead"],**result["static_holding_path"]))
    return rows


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
