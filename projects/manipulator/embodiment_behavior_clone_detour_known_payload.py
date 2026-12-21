"""Known-load counterfactual on the four first-hold payload mismatch failures."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_payload as baseline

SOURCE=("embodiment-behavior-clone-detour-payload-v1.json",
        "4f91824f1de8cf048cea6612420a6e288426d4077075ad86d8d2654321b89099")
hold=baseline.hold


def run(wall):
    archive=baseline.fb.dynamics.load(*SOURCE)
    rows={}
    for grams in ("225","275"):
        old=archive["cases"][f"{wall}mm"][grams]
        mass=old["plant_payload_kg"]
        if mass!=int(grams)/1000 or archive["controller_payload_kg"]!=.25:
            raise ValueError("Changed paired load")
        args=dict(plant_payload_kg=mass,controller_payload_kg=mass)
        motion=hold.leg.run(wall,**args)
        for key in ("initial_state","frozen_integral_rad_s2","last_hold_applied_nm"):
            if motion[key]!=old["motion"][key]:
                raise ValueError("Unmatched entry state or controller handoff")
        result=hold.run(wall,damping=13.2,arrival=motion,**args)
        rows[grams]=dict(plant_payload_kg=mass,controller_payload_kg=mass,motion=motion,hold=result,
            prior_status=old["hold"]["status"],prior_arrival_error_m=old["motion"]["arrival"]["position_error_m"],
            prior_first_end_ticks=old["hold"]["first_end_ticks"],last_window=baseline.damping.last_window(result)
            if result["status"]!="unreached" else None)
    return rows


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return baseline.fb.bc.seal(dict(schema="daedalus.bc_detour_known_payload.v1",source_sha256=SOURCE[1],
        cases=cases,first_hold_deadline_ticks=72,scope="Known physical payload supplied to both controllers "
        "from the first motion command. Same archived starting state, integral, physical plant, control gains "
        "and residual scoring as each fixed-compensation trial. No payload estimator, pickup dynamics, return "
        "or full cycle qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
