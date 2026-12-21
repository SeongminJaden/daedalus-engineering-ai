"""Continue a failed loaded hold with either the stale or corrected geometry."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from . import embodiment_behavior_clone_thin_mismatch as prior

fb, access = prior.fb, prior.access
SOURCE = "embodiment-behavior-clone-thin-mismatch-v1.json"
SOURCE_SHA = "d0cbffe96cd3be79a93429519608afd1e23d7bdfec62c7eb20c47c3374adaded"


def run(corrected):
    parent = fb.dynamics.load(SOURCE,SOURCE_SHA)
    failed = parent["stale"]
    src = fb.dynamics.load(prior.previous.SOURCE,parent["source_sha256"])
    _,_,pair,_,_,original,key = access.loaded.model.source.matched.inputs()
    plant = access.geometry(original,src["sections"])
    if (failed["loaded"]["hold"]["termination"]!="budget_exhausted" or failed["verification"]["eligible"]
        or failed["loaded"]["hold"]["trace"][-1]["position_norm_m"]<=.0005
        or key!=parent["controller_sha256"] or parent["plant_sha256"]!=src["sections"]["2"]["arm_sha256"]):
        raise ValueError("Expected the verified out-of-position failed state")
    target = np.array(src["goal_q_rad"])
    zeros = np.zeros(plant.dof)
    state = tuple(np.array(failed["last_state"][k]) for k in ("q_rad","v_rad_s"))
    stand = np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    delta = access.loaded.model.yaw_delta(plant.link("base_column"),access.loaded.model.source.DENSITY)
    solve = partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    state, hold = access.loaded.simulate(plant,state,[(target,zeros,zeros)]*73,delta,solve,stand,
        hold=True,steps=4,controller_payload_kg=.25,controller_arm=plant if corrected else original)
    row = dict(controller_sha256=parent["plant_sha256"] if corrected else key,
               last_state=access.bracket.snapshot(state),loaded=dict(hold=hold))
    if hold["termination"]=="confirmed":
        row["loaded"]["release_state"] = row["last_state"]
    row["verification"] = access.tare.access.check_hold(plant,target,row)
    boundary = failed["loaded"]["hold"]["trace"][-1]
    if any(hold["trace"][0][field]!=boundary[field] for field in ("position_error_base_m","speed_m_s")):
        raise ValueError("Discontinuous recovery boundary")
    return row


def study():
    parent = fb.dynamics.load(SOURCE,SOURCE_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = dict(zip(("stale","corrected"),pool.map(run,(False,True)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_thin_recovery.v1",source_sha256=SOURCE_SHA,
        plant_sha256=parent["plant_sha256"],plant_payload_kg=.25,controller_payload_kg=.25,plant_hz=192,controller_hz=48,
        initial_state=parent["stale"]["last_state"],original_verification=parent["stale"]["verification"],
        original_termination=parent["stale"]["loaded"]["hold"]["termination"],recovery_budget_ticks=72,cases=cases,
        scope="Same archived nonzero velocity and physical state at the end of the unsuccessful 1.5 s hold. "
              "Each continuation gets up to 72 new updates and stops on the first confirmed dwell. Ideal "
              "instantaneous controller geometry correction, sampled outer-box clearance, no task execution."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
