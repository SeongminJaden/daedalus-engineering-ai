"""Paired one-gram errors around each known payload on the revised first hold."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_behavior_clone_detour_known_payload as known

SOURCE=("embodiment-behavior-clone-detour-known-payload-v1.json",
        "31c33eb625123525e851b73fc33124f2a51dbcc6aad30fe4bc4db35bed8365af")
fb=known.baseline.fb


def run(wall):
    controls=fb.dynamics.load(*SOURCE)["cases"][f"{wall}mm"]
    rows=[]
    for grams in (225,275):
        ref=controls[str(grams)]
        actual=grams/1000
        if ref["controller_payload_kg"]!=actual or ref["plant_payload_kg"]!=actual:
            raise ValueError("Incorrect exact-mass control")
        for offset in (-1,1):
            indicated=(grams+offset)/1000
            args=dict(plant_payload_kg=actual,controller_payload_kg=indicated)
            motion=known.hold.leg.run(wall,**args)
            for key in ("initial_state","frozen_integral_rad_s2","last_hold_applied_nm"):
                if motion[key]!=ref["motion"][key]:
                    raise ValueError("Mismatched start")
            hold=known.hold.run(wall,damping=13.2,arrival=motion,**args)
            rows.append(dict(plant_g=grams,controller_g=grams+offset,error_g=offset,motion=motion,hold=hold,
                exact_release_tick=ref["hold"]["first_end_ticks"]["combined"],
                exact_arrival_error_m=ref["motion"]["arrival"]["position_error_m"],
                last_window=known.baseline.damping.last_window(hold) if hold["status"]!="unreached" else None))
    return rows


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_detour_payload_error.v1",source_sha256=SOURCE[1],cases=cases,
        first_hold_deadline_ticks=72,scope="Supplied scalar mass from detour start, with only signed one-gram "
        "compensation error changed. Physical point mass, motion/hold settings and actual-load gravity diagnostic "
        "are unchanged. Discrete first-hold tests, without a continuous tolerance bound or estimator."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,separators=(",",":"),allow_nan=False))
