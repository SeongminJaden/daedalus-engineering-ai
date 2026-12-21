"""Dispatch a single calibrated reading to a verified direct, model-matched trajectory."""
from functools import partial
import json
import numpy as np
from . import embodiment_behavior_clone_single_reading as single
from . import embodiment_behavior_clone_selected_task as paired

fb,access=single.fb,single.access
SOURCE="embodiment-behavior-clone-single-reading-v1.json"
SOURCE_SHA="721b604e160b1ec784bf9e872ea2c41d5fa1524bb0bdb4d663d68bf9d0f59d82"
STOPPED="embodiment-behavior-clone-selected-task-v1.json"
STOPPED_SHA="21cb685e564b438e5e943aa183a5aea9f1ddfc0975937cbbbc2150f52a3b04c0"


def dispatch(decision,plant_key,model_keys):
    if decision["status"]!="selected" or decision["selected_wall_mm"] is None:
        return dict(status="abstained",reason=decision["status"],trajectory_sha256=None,cycle_s=None)
    choice=decision["selected_wall_mm"]
    if model_keys[choice]!=plant_key:
        return dict(status="unassessed",reason="no matched replay for this model/plant combination",trajectory_sha256=None,cycle_s=None)
    return dict(status="matched",selected_wall_mm=choice,plant_sha256=plant_key,controller_sha256=model_keys[choice])


def study():
    signal=fb.dynamics.load(SOURCE,SOURCE_SHA)
    stopped=fb.dynamics.load(STOPPED,STOPPED_SHA)
    _,_,pair,_,_,base,_=access.loaded.model.source.matched.inputs()
    arms={w:access.tare.beam.section_arm(base,(50,70,w)) for w in (2,3)}
    keys={w:fb.bc._digest(a.model_dump(mode="json")) for w,a in arms.items()}
    thin=paired.comparison.thin
    thin_access=fb.dynamics.load(thin.SOURCE,thin.SOURCE_SHA)
    thick_access=fb.dynamics.load(thin.matched.control.SOURCE,thin_access["exact_control_sha256"])
    route=fb.dynamics.load(access.loaded.settle.replay.SOURCE,thin_access["route_sha256"])
    start,end=np.array(route["routes"]["direct"]["knots_rad"])
    v=np.array(signal["v_rad_s"])
    if (signal["q_rad"]!=start.tolist() or thin_access["start_q_rad"]!=start.tolist() or np.any(v) or
        signal["payload_kg"]!=.25 or thin_access["goal_q_rad"]!=end.tolist() or route["duration_s"]!=2.):
        raise ValueError("Changed initial state, point load or reference")
    if (thin_access["plant_payload_kg"]!=.25 or thin_access["controller_payload_kg"]!=.25 or
        thick_access["plant_payload_kg"]!=.25 or thick_access["rows"]["matched_192"]["controller_payload_kg"]!=.25 or
        thin_access["plant_hz"]!=192 or thick_access["rows"]["matched_192"]["plant_hz"]!=192 or
        thin_access["controller_hz"]!=48 or thick_access["controller_hz"]!=48):
        raise ValueError("Incompatible archived payload compensation or approach clock")
    predictions={w:np.array(signal["holding_torque_nm_by_wall"][str(w)])[1:3] for w in arms}
    offset=np.array(signal["calibrated_offsets_nm"])
    cases={}
    for wall in arms:
        label=f"{wall}mm"
        row=signal["cases"][str(wall)]
        decision=single.choose(row["raw_synthetic_nm"],predictions,offset,signal["error_nm"])
        link=dispatch(decision,keys[wall],keys)
        if decision!=row["decision"]:
            raise ValueError("Changed dispatch decision")
        if link["status"]!="matched":
            cases[label]=link
            continue
        ctrl=arms[decision["selected_wall_mm"]]
        arm=arms[wall]
        task_name=paired.comparison.previous.CONTROL if wall==2 else thin.matched.CONTROL
        former=stopped["cases"][label]
        task=fb.dynamics.load(task_name,former["matched_control_sha256"])
        if wall==2:
            access_hash=thin.SOURCE_SHA
            direct=thin_access["thin"]["loaded"]
            original_key=thin_access["sections"]["2"]["arm_sha256"]
        else:
            access_hash=thin_access["exact_control_sha256"]
            direct=thick_access["rows"]["matched_192"]["loaded"]
            original_key=thick_access["plant_sha256"]
        if (original_key!=keys[wall] or task["plant_sha256"]!=keys[wall] or task["source_sha256"]!=access_hash
            or task["initial_state"]!=direct["release_state"] or task["pose_sha256"]!=route["pose_sha256"]
            or task["controller_hz"]!=48 or task["plant_hz"]!=192 or former["controller_sha256"]!=keys[wall]):
            raise ValueError("Changed matched trajectory handoff or model")
        rho=access.loaded.model.source.DENSITY
        delta=access.loaded.model.yaw_delta(arm.link("base_column"),rho)
        solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
        stand=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
        refs=[fb.dynamics.quintic(start,end,i/96,2.) for i in (0,1)]
        _,test=access.loaded.simulate(arm,(start.copy(),v.copy()),refs,delta,solve,stand,
                                     steps=4,controller_payload_kg=.25,controller_arm=ctrl)
        if test["trace"]!=direct["approach"]["trace"][:2] or test["termination"]!="complete":
            raise ValueError("First dispatched update differs from control")
        ticks=[p["trace"][-1]["tick"] for p in (direct["approach"],direct["hold"],task["task"])]
        summary=paired.comparison.summary(task["task"],sum(ticks)/48)
        if summary!=former["direct"]:
            raise ValueError("Frozen direct summary mismatch")
        cases[label]=dict(**link,trajectory_sha256=former["matched_control_sha256"],access_sha256=access_hash,
            direct_summary=summary,phase_ticks=ticks,first_update_replayed=True,
            corner_dispatches=[dispatch(d,keys[wall],keys) for d in row["corners"]],
            stopped_cycle_s=former["selected"]["cycle_s"],
            acquisition_break_even_s=former["selected"]["cycle_s"]-summary["cycle_s"],
            unknown_offsets=dispatch(row["unknown_offset_control"],keys[wall],keys))
    controls={k:dispatch(d,None,keys) for k,d in signal["common_midpoint_controls"].items()}
    return fb.bc.seal(dict(schema="daedalus.bc_start_dispatch.v1",source_sha256=SOURCE_SHA,
        stopped_sha256=STOPPED_SHA,initial_q_rad=start.tolist(),initial_v_rad_s=v.tolist(),cases=cases,
        abstention_controls=controls,scope="Decisions use only calibrated synthetic start readings. Verified "
        "model identities, initial state, first simulated update, release continuity, frozen task and direct "
        "summary precede reuse of the remaining deterministic trajectory. Break-even is additional single-reading "
        "acquisition time compared to archived stopped selection with zero acquisition latency there. "
        "No measured reading latency, sensor accuracy or hardware validation."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
