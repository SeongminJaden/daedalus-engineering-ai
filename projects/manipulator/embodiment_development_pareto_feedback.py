"""Loaded feedback tracking of the three nominal short Pareto forearms."""
import json
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from . import embodiment_development_wall_corners as corners

prior=corners.prior
fb=prior.feedback
SOURCE=("embodiment-development-wall-corners-v1.json","90cb3c5e9e2aa1f05fa29441e5cab681e8b86b5a42cee79131fc0f6ade2ca2d3")
FIELDS=("policy_sha256","demo_sha256","pair_id","time_s","target_m","q_rad","qd_rad_s","interval_qdd_rad_s2","tool_after_m")


def study():
    read=prior.prior.geom.task.postures.prior.load
    source=read(*SOURCE)
    refs=read(*prior.payload.basis.SOURCE)
    parents={c["parent_design_sha256"] for group in source["cases"] for c in group}
    cases=sorted([c for c in refs["cases"] if c["design_sha256"] in parents],key=lambda c:c["wall_mm"])
    identities=[prior.prior.model._digest([[r[k] for k in FIELDS] for r in c["rollout"]]) for c in cases]
    if len(set(identities))!=1 or [c["wall_mm"] for c in cases]!=[2,3,4] or any(c["forearm_change_m"]!=-.02 for c in cases):
        raise ValueError("Unmatched policy, references or geometry")
    results=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        pending=[]
        for c in cases:
            arm=prior.replay.screen.section_arm(prior.prior.model._changed_forearm_length(prior.prior.model.build_arm(),-.02),(50,70,c["wall_mm"]))
            if prior.prior.model._digest(arm.model_dump(mode="json"))!=c["design_sha256"]:
                raise ValueError("Changed plant")
            ref=c["rollout"]
            futures=[pool.submit(fb.simulate,arm,ref,.25,n) for n in (10,20)]
            pending.append((c,ref,futures))
        for c,ref,futures in pending:
            runs=[f.result() for f in futures]
            for r in runs:
                r["peak_task_error_m"]=max(t["target_error_m"] for t in r["rows"])
                r["peak_requested_nm"]=max(abs(v) for t in r["rows"] if t["command"] for v in t["command"]["requested_nm"])
            errors=[np.array([t["target_error_m"] for t in r["rows"]]) for r in runs]
            matched=min(map(len,errors))
            results.append(dict(wall_mm=c["wall_mm"],design_sha256=c["design_sha256"],reference_sha256=prior.prior.model._digest(ref),
                reference_run_id=ref[0]["run_id"],selected_candidate_sha256=c["selected_candidate_sha256"],
                common_refinement_ticks=matched,max_error_change_m=float(max(abs(errors[1][:matched]-errors[0][:matched]))),
                runs=runs))
    result=dict(schema="daedalus.inspection_pareto_feedback.v1",source_sha256=SOURCE[1],motion_sha256=prior.payload.basis.SOURCE[1],
                common_reference_fields=FIELDS,common_reference_sha256=identities[0],policy_sha256=ref[0]["policy_sha256"],
                demo_sha256=ref[0]["demo_sha256"],kp=fb.plant.fb.KP,kd=fb.plant.fb.KD,control_hz=20,torque_limit_nm=10.,
                cases=results,scope="Known 250 g point payload at tool origin in controller and plant. Rest start; 28 task ticks; clipped zero-order-held torque, midpoint rigid-body integration. Two-rate numerical sensitivity only. Actual clearance, vibration, structural response and hardware unassessed.")
    return dict(result,content_sha256=prior.prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
