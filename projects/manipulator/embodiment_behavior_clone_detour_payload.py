"""First detour motion and strict hold with a fixed nominal controller payload."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_revised_structure as structural
from . import embodiment_behavior_clone_detour_damping as damping

hold=damping.hold
fb=hold.hold.fb


def run(wall):
    name=f"{wall}mm"
    out=fb.dynamics.load(*structural.SOURCES["outbound"])["cases"][name]
    ref=fb.dynamics.load(*structural.SOURCES["first_hold"])["cases"][name]
    cases={}
    for mass in (.25,.225,.275):
        motion=hold.leg.run(wall,plant_payload_kg=mass)
        result=hold.run(wall,damping=13.2,plant_payload_kg=mass,arrival=motion)
        if mass==.25 and (motion!=out or result!=ref):
            raise ValueError("Nominal trajectory failed full paired reproduction")
        if motion["initial_state"]!=out["initial_state"] or motion["first_motion_applied_nm"]!=out["first_motion_applied_nm"]:
            raise ValueError("Initial condition or controller uses perturbed mass")
        cases[str(round(mass*1000))]=dict(plant_payload_kg=mass,motion=motion,hold=result,
            nominal_reproduced=mass==.25,last_window=damping.last_window(result) if result["status"]!="unreached" else None)
    return cases


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_payload.v1",cases=cases,controller_payload_kg=.25,
        source_sha256={k:structural.SOURCES[k][1] for k in ("outbound","first_hold")},
        scope="Point payload changes at detour start from the same archived nominal state and carried integral. "
              "Both motion and hold torque controllers assume 250 g. Applied command minus actual-plant modeled "
              "static gravity is a diagnostic only, evaluated with the true load. Stop at original first-hold "
              "deadline or earlier release. No physical pickup, downstream replay or revised structural ranking."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
