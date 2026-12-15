"""Compare explicit bolt positions with an equal mass at the plate assembly center."""
import json
import math
from pathlib import Path

from projects.manipulator.drive_mount_gravity import drive_mount_gravity,read_bom


def study(data):
    def read(key):
        return json.loads((data/f"offset-grip-{key}.json").read_text())

    fixture = read("plate-limits")
    load = dict(read("static-loads"),payload_com_m=[-.104,.03555,-.00059],
                fixture_mass_kg=fixture["assembly_g"]/1000,fixture_com_m=fixture["com_m"])
    bom = read_bom(data/"offset-grip-flex-bom.csv")
    poses,masses = read("mount-poses"),read("flex-masses")
    trial = next(r for r in read("rear-wall")["rows"] if r["passes"] and r["depth_mm"]==fixture["depth_m"]*1000)
    length = trial["length_mm"]
    seat = 10.2-fixture["depth_m"]*1000+.8
    shank = math.pi*1.25**2*length
    head = math.pi*2.25**2*2.5
    x = seat+(head*1.25-shank*length/2)/(head+shank)
    mass = (head+shank)*7850e-9
    centers = read("corrected-rotation")["fit"]["flange_centers_yz_m"]
    bolts = [dict(name=f"B{i}",mass_kg=mass,com_m=[x/1000,*yz]) for i,yz in enumerate(centers,1)]
    rows = []
    for name,items in (("bare",[]),("at_fixture_com",[dict(name="group",mass_kg=len(bolts)*mass,com_m=fixture["com_m"])]),
                       ("installed",bolts)):
        case = dict(load,bolt_hardware=items) if items else load
        r = drive_mount_gravity(bom,masses,poses,static_loads=case,size_static_payload=True,
                                payload_com_tolerance_m=[.0004]*3)["static_holding"]
        cap = r["payload_capacity"]["placement_tolerance"]["continuous_proxy"]
        witness = cap["upper_witnesses"][0]
        torques = [j for p in r["poses"].values() for j in p["joints"].values()]
        peak = max(torques,key=lambda j:abs(j["components_nm"].get("bolts_nm",0)))
        rows.append(dict(case=name,reserve_g=1000*(cap["maximum_payload_kg"]-load["payload_kg"]),
                         shoulder_limit_kg=cap["per_joint"]["j2_shoulder"]["maximum_payload_kg"],
                         limiting=witness,largest_bolt_torque_nm=peak["components_nm"].get("bolts_nm",0),
                         peak_pose=peak["pose"] if items else None,peak_joint=peak["joint"] if items else None))
    return dict(length_mm=length,bolt_hardware=bolts,assembly_g=fixture["assembly_g"]+1000*mass*len(bolts),rows=rows)


if __name__=="__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
