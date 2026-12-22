"""Run the registered inspection fixture from the three selected approach endpoints."""
import json
import numpy as np
from . import embodiment_development_postures as postures

SOURCE = ("embodiment-development-postures-v1.json",
          "0b0cdd842ed4948b54cbc4e96c8a3b5c267ff4da06b07446f9077400897a4201")
model = postures.prior.aligned


def study():
    parent = postures.prior.load(*SOURCE)
    control = postures.prior.load(*postures.prior.SOURCE)
    keys = ("target_m","time_s","design_sha256","demo_sha256","policy_sha256","pair_id","configured_dt_s",
            "speed_limits_rad_s","acceleration_limits_rad_s2","torque_limits_nm")
    cases = []
    for case,original in zip(parent["cases"],control["cases"],strict=True):
        sel = case["selected"]
        candidate = next(c for c in case["candidates"] if c["candidate_sha256"]==sel["candidate_sha256"])
        baseline = next(c for c in case["candidates"] if c["candidate_sha256"]==case["original_candidate_sha256"])
        approach = sel["approach"]
        a,b = (np.array(approach[key]) for key in ("start_q_rad","end_q_rad"))
        q,v,_ = postures.prior.transition.design.fb.dynamics.quintic(a,b,1.,parent["shared_duration_s"])
        if (candidate["ik"]["retarget_q_rad"]!=b.tolist() or not approach["passes_primary"]
                or original["initial_ik"]!=baseline["ik"] or original["rollout"][0]["design_sha256"]!=case["design_sha256"]):
            raise ValueError("Changed selected endpoint or original control")
        delta = case["forearm_change_m"]
        rows = list(model.rollout_rows(model.DATA/"embodiment-policy-v1.json",model.DATA/"embodiment-demo-development-v1.json",
                        .05,expected_split="development",accelerations=(8.,)*6,length_changes=(delta,),initial_q_rad=b))
        if (not np.allclose(q,rows[0]["q_rad"],rtol=0,atol=1e-14) or v.tolist()!=rows[0]["qd_rad_s"]
                or any(r[k]!=base[k] for r,base in zip(rows,original["rollout"]) for k in keys)):
            raise ValueError("Handoff or paired task inputs changed")
        cases.append(dict(forearm_change_m=delta,selected_candidate_sha256=sel["candidate_sha256"],
            original_candidate_sha256=baseline["candidate_sha256"],original_task_run_id=original["rollout"][0]["run_id"],
            original_endpoint_ground_margin_m=baseline["endpoint"]["worst"]["ground_m"]["margin"],
            original_approach_passes=case["original_approach_passes"],original_task=original["aligned"],
            selected_approach_passes=approach["passes_primary"],handoff_q_max_difference_rad=float(max(abs(q-rows[0]["q_rad"]))),
            handoff_qd_max_difference_rad_s=float(max(abs(v-rows[0]["qd_rad_s"]))),task=model.scores(rows),
            rollout=rows,dynamics=list(model.assess_motion(rows,(10.,)*6))))
    result=dict(schema="daedalus.inspection_posture_task.v1",source_sha256=SOURCE[1],
                original_task_source_sha256=postures.prior.SOURCE[1],cases=cases,
                scope="Boundary of prescribed approach, not a feedback-tracked approach. Task kinematic rollout starts at the selected joint state at rest. Sampled position and static torque, interior unloaded inverse dynamics only. Approach clearance does not certify task geometry or continuous motion.")
    return dict(result,content_sha256=model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
