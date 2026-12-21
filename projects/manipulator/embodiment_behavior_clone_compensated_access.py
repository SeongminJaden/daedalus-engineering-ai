"""Refine the mismatch failure clock and test matched point-load compensation."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from . import embodiment_behavior_clone_loaded_access as loaded

fb=loaded.fb
SOURCE="embodiment-behavior-clone-loaded-access-v1.json"
SOURCE_SHA="70351d1761efaff96654b771f53dc773cd125f2172688fc5368e3ecee787b6c0"


def summarize(row,steps):
    a=row["approach"]
    failure=a["failure"]
    overlap=next((f for f in a["clearance"]["failed"] if f["observed"]=="envelope_overlap"),None)
    hold=row["hold"]
    return dict(approach_termination=a["termination"],failure_time_s=None if failure is None else
        (failure["tick"]+failure.get("substep",0)/steps)/fb.HZ,first_overlap=overlap,
        approach_torque_headroom_nm=a["requested_headroom_nm"],approach_clipped=a["clipped_updates"],
        final_observed_approach_error_m=a["trace"][-1]["position_norm_m"],
        hold_status=None if hold is None else hold["termination"],confirmed_dwell_s=None if hold is None else hold["dwell"]["first_confirmed_s"])


def run(config):
    steps,mass=config
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    access=fb.dynamics.load(loaded.settle.replay.SOURCE,src["access_sha256"])
    _,_,pair,_,_,arm,key=loaded.model.source.matched.inputs()
    start,end=np.array(access["routes"]["direct"]["knots_rad"])
    if key!=src["plant_sha256"] or src["plant_payload_kg"]!=.25 or access["duration_s"]!=2.:
        raise ValueError("Changed point load, approach or arm")
    stand_start=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    result=loaded.run_loaded(arm,start,end,stand_start,.25,steps=steps,controller_payload_kg=mass)
    return dict(plant_hz=steps*fb.HZ,controller_payload_kg=mass,loaded=result,summary=summarize(result,steps))


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=dict(zip(("mismatch_384","matched_192"),pool.map(run,((8,0.),(4,.25))),strict=True))
    old=src["loaded"]
    rows["mismatch_192"]=dict(plant_hz=192,controller_payload_kg=0.,loaded=old,summary=summarize(old,4))
    return fb.bc.seal(dict(schema="daedalus.bc_compensated_access.v1",source_sha256=SOURCE_SHA,
        plant_sha256=src["plant_sha256"],plant_payload_kg=.25,controller_hz=48,rows=rows,
        scope="Change only midpoint plant substep or controller point payload relative to the frozen mismatch. "
              "Compensated feedback includes the verified payload mass matrix, gravity and velocity bias. "
              "Hold starts only on completed motion, stops at first 250 ms of sampled settling or 1.5 s timeout. "
              "Retain the complete physical release state for subsequent replay. Overlap is a sampled box diagnostic, "
              "with no contact dynamics, flexible response or physical measurement."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
