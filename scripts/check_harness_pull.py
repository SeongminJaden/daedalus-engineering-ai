"""Compare prescribed forces and anchored spring loads at a harness clamp."""
import json
from itertools import product
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data,*,frames=False,tethers=False,rated=False):
    tethers = tethers or rated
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
        if tethers:
            tests = [(rest,"spring") for rest in (.20,.30,.40,.50,.60)]
        for setting,frame in tests:
            cases = []
            for shift in product(*zip(*limits)):
                def moved(point):
                    return [x+d for x,d in zip(point,shift)]
                cable = dict(name="harness",linear_density_kg_m=install["linear_density_kg_m"],
                             bend_radii_m=install["bend_radii_m"],
                             points_m=list(map(moved,[[.02,0,0],[.02,y,0],[.20,y,0],[.20,0,0]])))
                point = moved([.11,y,0])
                trial = dict(load,cable_routes=[cable])
                if tethers:
                    trial["spring_tethers"] = [dict(name="lead",point_m=point,
                        anchor_world_m=[.60,.20,.25],rest_length_m=setting,stiffness_n_m=0.5)]
                    if rated:
                        trial["spring_tethers"][0].update(max_tension_n=.08,max_extension_m=.15)
                elif setting:
                    trial["external_point_forces"] = [dict(name="tether",point_m=point,
                                                           force_n=[0,0,setting],force_frame=frame)]
                result = drive_mount_gravity(bom,masses,poses,static_loads=trial,size_static_payload=True,
                                             payload_com_tolerance_m=[.0004]*3)["static_holding"]
                cap = result["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
                if cap["maximum_payload_kg"] is None:
                    raise ValueError(f"No common payload for {frame=} {setting=} {shift=}")
                w = cap["upper_witnesses"][0]
                wrist = result["poses"]["tilted"]["joints"]["j6_tool_roll"]["components_nm"]
                cases.append(dict(y_mm=candidate["y_mm"],shift_m=shift,
                                  wrist_reaction_nm=wrist.get("tethers_nm" if tethers else "external_forces_nm",0),
                                  joint=w["joint"],pose=w["pose"],
                                  reserve_g=1000*(cap["maximum_payload_kg"]-load["payload_kg"])))
                if tethers:
                    case = cases[-1]
                    if rated:
                        rating = result["spring_tether_limits"]
                        case["rated_pass"] = rating["all_limits_pass"]
                        case["criteria"] = rating["tethers"]["lead"]["criteria"]
                    case["rest_length_m"] = setting
                    case["tension_n"] = {k:v["spring_tethers"]["lead"]["tension_n"]
                                         for k,v in result["poses"].items()}
                else:
                    cases[-1]["force_z_n"] = setting
            rows.append(min(cases,key=lambda r:r["reserve_g"]))
            if rated:
                worst = max(cases,key=lambda r:max(r["tension_n"].values()))
                rows[-1] = dict(rows[-1],rating_shift_m=worst["shift_m"],criteria=worst["criteria"],
                                rated_pass=all(c["rated_pass"] for c in cases),
                                corners_passing_both=sum(c["rated_pass"] and c["reserve_g"]>=0 for c in cases))
            if tethers or frames:
                rows[-1]["maximum_corner_reserve_g"] = max(r["reserve_g"] for r in cases)
            if frames:
                rows[-1]["force_frame"] = frame
    return dict(payload_kg=load["payload_kg"],rows=rows)


if __name__=="__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--rated",action="store_true",help="Check 80 mN tension and 150 mm extension limits")
    mode.add_argument("--tethers",action="store_true",help="Sweep free length at a fixed world anchor")
    mode.add_argument("--frames",action="store_true",help="Compare tool-following and world-fixed Z forces")
    print(json.dumps(study(Path("docs/physical_ai"),**vars(parser.parse_args())),indent=2,allow_nan=False))
