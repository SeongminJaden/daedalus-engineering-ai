"""Complete the frozen thin-arm task after the intermediate calibration stop."""
import json
import numpy as np
from . import embodiment_behavior_clone_recovered_task as previous

fb, thin = previous.fb, previous.thin
SOURCE = "embodiment-behavior-clone-calibration-second-v1.json"
SOURCE_SHA = "e3620f2cfe39fd784fa06257252477fa4d3684fc08a776094fcc2bb455f31949"
REACTIVE = "embodiment-behavior-clone-recovered-task-v1.json"
REACTIVE_SHA = "97e2bac33c1ea41fd25d2528c3253b9ea2c65df8b74c788ea50a879aa31830aa"


def summary(task,clock):
    return dict(cycle_s=clock,checks=task["checks"],four_knots=task["knot_checks"],tracking_rms_m=task["tracking_rms_m"],
                peak_rotation_error_rad=task["max_angle_vs_original_reference_rad"],torque_headroom_nm=task["requested_headroom_nm"],
                clipped_updates=task["clipped_updates"],minimum_sampled_gap_m=min(
                    e["margin_m"] for e in task["clearance"]["minima"]["observed"].values()))


def study():
    release=fb.dynamics.load(SOURCE,SOURCE_SHA)
    reactive=fb.dynamics.load(REACTIVE,REACTIVE_SHA)
    direct=fb.dynamics.load(previous.CONTROL,reactive["matched_task_sha256"])
    access=fb.dynamics.load(thin.SOURCE,release["direct_sha256"])
    arm=thin.access.geometry(thin.access.loaded.model.source.matched.inputs()[-2],access["sections"])
    key=release["plant_sha256"]
    if (key!=direct["plant_sha256"] or key!=reactive["plant_sha256"] or direct["pose_sha256"]!=reactive["pose_sha256"]
        or release["stale_status"]!="unreached" or not release["final_verification"]["eligible"]):
        raise ValueError("Changed design, frozen task or release eligibility")
    initial=release["last_state"]
    trial=dict(last_state=initial,loaded=dict(hold=release["final_hold"],release_state=initial))
    if thin.access.tare.access.check_hold(arm,access["goal_q_rad"],trial)!=release["final_verification"]:
        raise ValueError("Release state verification failed")
    state=tuple(np.array(initial[k]) for k in ("q_rad","v_rad_s"))
    last,task=thin.matched.control.run_task(state,.25,key,installed_arm=arm)
    clock=None if task["termination"]!="complete" else release["elapsed_to_final_release_s"]+task["trace"][-1]["tick"]/48
    rows=dict(stopped=summary(task,clock),
              direct=summary(direct["task"],reactive["matched_cycle"]["completed_cycle_s"]),
              reactive=summary(reactive["task"],reactive["corrected_cycle"]["completed_cycle_s"]))
    return fb.bc.seal(dict(schema="daedalus.bc_stopped_task.v1",source_sha256=SOURCE_SHA,reactive_sha256=REACTIVE_SHA,
        direct_sha256=reactive["matched_task_sha256"],plant_sha256=key,pose_sha256=direct["pose_sha256"],
        plant_hz=192,controller_hz=48,plant_payload_kg=.25,controller_payload_kg=.25,initial_state=initial,
        last_state=last,task=task,cases=rows,stale_status=release["stale_status"],
        acquisition_assumption=dict(holds=2,additional_seconds_per_hold=.05,
            adjusted_stopped_cycle_s=None if clock is None else clock+.1,
            break_even_total_acquisition_vs_reactive_s=None if clock is None else rows["reactive"]["cycle_s"]-clock),
        scope="Known matched 2 mm controller on the stopped route. Timing begins at the common approach start "
              "and ends after the 72nd task update. Two 50 ms acquisitions are a separate additive timing "
              "assumption with no simulated state change. Static sensing, model identification, switching "
              "latency, flexible motion and hardware execution unmeasured."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
