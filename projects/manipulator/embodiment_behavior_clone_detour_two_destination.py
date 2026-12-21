"""Destination holds from the four return arrivals after online mass fitting."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_destination as dest
from . import embodiment_behavior_clone_detour_two_return as ret

SOURCE=("embodiment-behavior-clone-detour-two-return-v1.json",
        "ad625a5e6eb35a8b4d737ecb721a714acad49089ba508f4bcdb5502abe0cd48f")
fb=ret.fb


def run(wall):
    name=f"{wall}mm"
    returns=fb.dynamics.load(*SOURCE)
    source=fb.dynamics.load(*ret.SOURCE)["cases"][name]
    if returns["source_sha256"]!=ret.SOURCE[1]:
        raise ValueError("Changed release lineage")
    rows={}
    for key,inbound in returns["cases"][name].items():
        first=source[key]["hold"]
        mass=inbound["controller_payload_kg"]
        if inbound["source_release_sha256"]!=fb.bc._digest(first) or mass!=source[key]["controller_mass_kg"]:
            raise ValueError("Different first-hold release or fitted payload")
        motion=inbound["motion"]
        parent=dict(cases={name:motion},leg_updates=returns["leg_updates"],target_q_rad=returns["target_q_rad"])
        h=dest.from_arrival(wall,parent,first["status"],13.2,proportional=39.6,
                            plant_payload_kg=inbound["plant_payload_kg"],controller_payload_kg=mass)
        rows[key]=dict(hold=h,source_arrival_sha256=fb.bc._digest(motion["arrival"]),
                       controller_payload_kg=mass,plant_payload_kg=inbound["plant_payload_kg"],
                       first_release_tick=motion["release_tick"],observed_time_s=h["elapsed_detour_s"],
                       completed_time_s=h["elapsed_detour_s"] if h["release_eligible"] else None,
                       both_strict=first["release_eligible"] and motion["release_tick"]<=72 and h["release_eligible"])
    return rows


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_two_destination.v1",source_sha256=SOURCE[1],
        first_hold_source_sha256=ret.SOURCE[1],cases=cases,control_hz=48,plant_hz=192,deadline=72,
        proportional_s2=39.6,damping_s1=13.2,integral_s3=48.,scope="Hold resumes the frozen return integral "
        "from actual q/v; controller retains outbound estimate. Simulated residual uses true plant static gravity. "
        "Total time includes outbound, first hold, return and observed destination commands. "
        "Clearance sampled at control ticks. Structural response and hardware performance unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
