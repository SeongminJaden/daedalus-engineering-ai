"""Known synthetic payload-model mismatch on the fixed 250 g inspection plant."""
import json
from concurrent.futures import ProcessPoolExecutor
from . import embodiment_development_payload_feedback as feedback

SOURCE = ("embodiment-development-payload-feedback-v1.json",
          "fc780a88cf73a71d3b13f2bfddf462c1e75aad7e7dc87ca97e09cc74a0f1d3dc")


def study():
    prior=feedback.study_load.prior
    read=prior.geom.task.postures.prior.load
    baseline=read(*SOURCE)
    frozen=read(*feedback.study_load.basis.SOURCE)
    case,=[c for c in frozen["cases"] if c["design_sha256"]==baseline["design_sha256"]]
    refs=case["rollout"]
    arm=prior.model._changed_forearm_length(prior.model.build_arm(),.02)
    if (prior.model._digest(arm.model_dump(mode="json"))!=baseline["design_sha256"]
            or prior.model._digest(refs)!=baseline["reference_sha256"] or refs[0]["run_id"]!=baseline["reference_run_id"]
            or (baseline["kp"],baseline["kd"])!=(feedback.plant.fb.KP,feedback.plant.fb.KD)):
        raise ValueError("Changed design, reference or feedback gains")
    runs={(r["plant_hz"],r["controller_payload_kg"]):r for r in baseline["runs"]}
    with ProcessPoolExecutor(max_workers=2) as workers:
        futures=[workers.submit(feedback.simulate,arm,refs,m,n) for n in (10,20) for m in (.125,.375,.5)]
        for future in futures:
            r=future.result()
            runs[(r["plant_hz"],r["controller_payload_kg"])]=r
    rows=[]
    for key,r in sorted(runs.items()):
        commands=[row["command"] for row in r["rows"] if row["command"] is not None]
        peak=lambda k:max(abs(v) for c in commands for v in c[k])
        rows.append(dict(run=r,reused_control=key[1] in (0.,.25),peak_error_m=max(s["target_error_m"] for s in r["rows"]),
                         peak_requested_nm=peak("requested_nm"),peak_applied_nm=peak("applied_nm")))
    common={k:baseline[k] for k in ("motion_sha256","design_sha256","reference_run_id","reference_sha256","initial_q_rad","initial_qd_rad_s",
                                      "selected_candidate_sha256","policy_sha256","demo_sha256","kp","kd","control_hz","torque_limit_nm")}
    result=dict(schema="daedalus.inspection_payload_mismatch.v1",source_sha256=SOURCE[1],**common,cases=rows,
                scope="Simulation only. Fixed known synthetic 250 g point payload at TCP; prescribed controller estimates, not fitted values. Identical task and seed. No geometry, deformation or hardware qualification.")
    return dict(result,content_sha256=prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
