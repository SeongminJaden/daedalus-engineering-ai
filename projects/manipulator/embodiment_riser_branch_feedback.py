"""Replay the uncompensated task-target branch with the frozen adaptive feedback policy."""
import json
import numpy as np

from . import embodiment_riser_branch_load as loads
from . import embodiment_transfer_closed_loop as runner

PARENT="embodiment-riser-branch-load-v1.json"
PARENT_SHA="f12d198e132e8764e027dea7e1df30b046d70bd73063c675cd0c6939ac04a29f"
V12="embodiment-transfer-closed-loop-v12.json"
V12_SHA="4e8bd8a0bab764833412d9a46a78e405a7c2c5883336b8e8b4918e28344de30e"


def raw_command(spline):
    if not spline["continuous_joint_checks_pass"] or spline["branch"]!=[1,4] or spline["duration_s"]!=2.:
        raise ValueError("Expected the passing raw 1 to 4 branch")
    return dict(command_ik=[dict(q_rad=q) for q in spline["q_rad"]],times_s=spline["times_s"],
                rates_rad_s=spline["rates_rad_s"],status="pass")


def study(*, observe_pose=None, observe_final_pose=None, plant_addition=None, observe_structure=None, torque_addition=None, early_payload_fit=None, physical_wall_mm=None):
    prior=runner.fixture.load(PARENT,PARENT_SHA)
    spline=runner.fixture.load(loads.PARENT,prior["parent_sha256"])
    if not all(prior["checks"].values()) or prior["task_sha256"]!=spline["task_sha256"]:
        raise ValueError("Expected passing prescribed-motion source")
    reference=runner.fixture.load(V12,V12_SHA)
    old=max(reference["cases"],key=lambda r:r["trial"]["support"]["lower_nm_rad"])
    manifest,protocol=runner.cmds.qualification.assets()
    cell=old["condition"]
    if (cell["physical_wall_mm"],cell["assignment"],cell["velocity_phase"],cell["predictor_and_estimator_wall_mm"])!=(5.94,"torque_only",.5,5.92):
        raise ValueError("Unexpected governing case")
    task,=(t for t in manifest["tasks"] if t["task_sha256"]==old["task_sha256"]==spline["task_sha256"])
    _,design,arm=next(t for t in runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=protocol["embodiment"]["reference_candidate_sha256"]:
        raise ValueError("Frozen candidate identity mismatch")
    raw=raw_command(spline)
    inp=runner.adapter(arm,task,design,raw)
    if physical_wall_mm is not None:
        cell=dict(cell,physical_wall_mm=physical_wall_mm)
        inp["fixed_torque_wall_mm"]=cell["torque_wall_mm"]
        inp["expected_model_walls_m"]=[v/1000 for v in (physical_wall_mm,cell["torque_wall_mm"],
            cell["predictor_and_estimator_wall_mm"],cell["predictor_and_estimator_wall_mm"])]
    if early_payload_fit is not None:
        inp["early_payload_fit"] = early_payload_fit
    if torque_addition is not None:
        inp["torque_addition"] = torque_addition
    if plant_addition is not None:
        inp["plant_addition"] = plant_addition
    if observe_final_pose is not None:
        inp["observe_final_pose"]=observe_final_pose
    joints=arm.actuated_joints()
    low,high=(np.array([getattr(j,k) for j in joints]) for k in ("lower_limit","upper_limit"))
    positions=[]
    def observe(state,*beam_response):
        if observe_structure is not None:
            observe_structure(state,*beam_response)
        if state["tick"]!=len(positions):
            raise ValueError("Noncontiguous tracked states")
        positions.append(state["q_rad"])
        if observe_pose is not None:
            observe_pose(state["tick"],state["q_rad"])
    f=protocol["controller"]["cumulative_adoption_fractions"]
    trial=runner.pilot.simulate(len(f),wall_mm=cell["physical_wall_mm"],adoption_fractions=f,task_id=task["task_id"],
                                task_sha256=task["task_sha256"],velocity_phase=cell["velocity_phase"],command_input=inp,
                                indicated_mm=cell["predictor_and_estimator_wall_mm"],torque_matches_physical=True,observe=observe)
    control=runner.fixture.load(runner.evidence.CONTROL,protocol["source_sha256"][runner.evidence.CONTROL])
    score=runner.evidence.cell(round(1000*(cell["predictor_and_estimator_wall_mm"]-cell["physical_wall_mm"])),trial,control)
    reasons=list(score["failure_reasons"])
    if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
        reasons.append("unassessed_payload_estimate")
    array=np.array(positions)
    if trial["sample_count"]!=len(array) or not np.array_equal(array[0],spline["q_rad"][0]):
        raise ValueError("Tracked initial posture or sample count differs")
    gaps=np.minimum(array-low,high-array)
    tick,axis=np.unravel_index(np.argmin(gaps),gaps.shape)
    original=old["trial"]
    return dict(schema="daedalus.riser_branch_feedback.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,
                v12_sha256=V12_SHA,raw_spline_sha256=prior["parent_sha256"],task_sha256=task["task_sha256"],branch=[1,4],
                command="Raw task-target IK spline without feedforward gravity correction",condition=cell,limits=protocol["limits"],
                trial=trial,score=score,status="fail" if reasons else "pass",failure_reasons=reasons,
                minimum_substep_start_stop_margin=dict(joint=joints[axis].name,time_s=float(tick/192),rad=float(gaps[tick,axis])),
                archived_compensated_branch=dict(rigid=original["rigid"],peak=original["common_support_peaks"]["displacement_m"],
                                                 support=original["support"],failure_reasons=old["failure_reasons"]),
                scope="Simulated rigid feedback starting on the selected raw IK branch. Joint travel checked after each RK4 step. "
                      "Support response is one-way and sampled at substep starts. Archived compensated trial also used a different "
                      "IK branch, so its comparison cannot isolate compensation. Collision and hardware validation remain open.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
