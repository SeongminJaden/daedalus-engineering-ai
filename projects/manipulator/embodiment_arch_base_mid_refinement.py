"""Plant-step refinement at the 130 mm base only, under the original 40 Hz policy route."""
import json

import numpy as np
from . import embodiment_arch_base_dynamic as parent
from . import embodiment_cartesian_retime_feedback as feedback

SOURCE = ("embodiment-arch-base-dynamic-mid-v1.json","1e9ca6ca61ed796b9cbe1c4c140618b5f81cd1727a97c8ff6ad93cd2e720e6fa")


def study():
    prev = parent.wall.previous
    load, bc = prev.family.base.retime.policy.segments.load, prev.family.bc
    mid = load(*SOURCE)
    baseline = mid["midpoint_run"]
    origin = load(*parent.wall.SOURCE)
    traces = load(*prev.lineage.SOURCE)
    group, = (g for g in traces["groups"] if g["source_record_id"] == mid["lineage"]["source_record_id"])
    targets = group["variants"]["both"]
    ref = origin["variants"]["both"]
    original = bc._changed_forearm_length(bc.build_arm(),.02)
    arm = original.model_copy(deep=True)
    arm.link("base_column").genome.section.outer_height_m = .13
    dt = mid["segment_s"]
    protocol = mid["lineage"]["protocol"]
    if (bc._digest(arm.model_dump(mode="json")) != baseline["design_sha256"]
            or bc._digest(prev.adapter.contract()) != mid["lineage"]["contract_sha256"]
            or group["source_task_id"] != mid["lineage"]["source_task_id"] or targets["target_sha256"] != mid["targets_sha256"]
            or bc._digest(targets["rows"]) != mid["source_rows_sha256"] or bc._digest(ref["calls"]) != mid["calls_sha256"]
            or dt != ref["segment_s"] or mid["initial_q_rad"] != targets["rows"][0]["retained_q_rad"]
            or mid["initial_qd_rad_s"] != [0.]*6 or protocol["payload_kg"] != 0.
            or (feedback.CONTROL_HZ,feedback.fb.KP,feedback.fb.KD) != (protocol["control_hz"],protocol["kp"],protocol["kd"])):
        raise ValueError("Design, frozen commands, clock, controller or initial state changed")
    parent.wall.verify_pair(original,arm,targets["rows"],ref)
    run = feedback.replay(arm,targets,dt,1600,
                         hold_acceleration=prev.dynamics.structure.slowing.shelf.position.position_acceleration)
    old_times = [c["time_s"] for c in baseline["commands"]]
    if old_times != feedback.command_times(3*dt) or [s["time_s"] for s in run["sites"]] != [s["time_s"] for s in baseline["sites"]]:
        raise ValueError("Control clock or waypoint deadlines differ")
    new_times = [c["time_s"] for c in run["commands"]]
    if new_times != old_times[:len(new_times)] or (not run["failure"] and new_times != old_times):
        raise ValueError("Refined replay issued unmatched commands")
    refined = parent.summarize(run,3*dt)
    errors = [None if a["error_m"] is None or b["error_m"] is None else b["error_m"]-a["error_m"]
              for a,b in zip(baseline["sites"],refined["sites"],strict=True)]
    differences = {k:(np.array(refined[k])-baseline[k]).tolist()
                   for k in ("peak_abs_requested_nm","peak_abs_applied_nm","time_weighted_rms_applied_nm")}
    changes = [[new["applied_nm"][i]-old["applied_nm"][i] for i in range(6)]
               for old,new in zip(baseline["commands"],refined["commands"])]
    return dict(schema="daedalus.arch_base_mid_refinement.v1",sources=dict([SOURCE,parent.wall.SOURCE,prev.lineage.SOURCE]),
                lineage=mid["lineage"],calls_sha256=mid["calls_sha256"],source_rows_sha256=mid["source_rows_sha256"],
                targets_sha256=mid["targets_sha256"],design_sha256=baseline["design_sha256"],joint_names=mid["joint_names"],
                segment_s=dt,control_hz=feedback.CONTROL_HZ,baseline_plant_hz=800,refined_plant_hz=1600,
                refined=refined,baseline_sites=baseline["sites"],site_error_delta_m=errors,torque_delta_nm=differences,
                signed_applied_delta_nm_by_common_command=changes,
                scope="One unloaded timed synthetic arch case. Reference, thresholds, controller events and deadline times "
                      "are fixed. Applied commands are recomputed from each grid's state. Two-grid comparison only; "
                      "no continuum error bound, achieved convergence order, actuator rating or physical tracking claim.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
