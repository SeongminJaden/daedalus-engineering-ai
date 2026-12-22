"""Discrete envelope checks on integrated 400 Hz loaded inspection states."""
from concurrent.futures import ProcessPoolExecutor
import json
from . import embodiment_development_pareto_feedback as paired
from .embodiment_development_task_geometry import checks

SOURCE=("embodiment-development-pareto-feedback-v1.json","9ffdadbc5e7a88be6f22c437ecb4b35d8d136c7cce496ffff11a86339f59b098")


def evaluate(case,refs):
    model=paired.prior.prior.model
    arm=paired.prior.replay.screen.section_arm(model._changed_forearm_length(model.build_arm(),-.02),(50,70,case["wall_mm"]))
    if model._digest(arm.model_dump(mode="json"))!=case["design_sha256"] or model._digest(refs)!=case["reference_sha256"]:
        raise ValueError("Changed design or reference")
    states=[]
    def observe(index,q,v):
        states.append(dict(index=index,q_rad=q.tolist(),v_rad_s=v.tolist()))
    expected,=[r for r in case["runs"] if r["plant_hz"]==400]
    run=paired.fb.simulate(arm,refs,.25,20,observe_state=observe)
    if run!={k:v for k,v in expected.items() if k not in ("peak_requested_nm","peak_task_error_m")}:
        raise ValueError("Observed replay differs from frozen run")
    minima={}
    failures=[]
    count=0
    for state in states:
        for check in checks(arm,state["q_rad"]):
            count+=1
            channel=check["channel"]
            witness=dict(index=state["index"],time_s=state["index"]/400,**check)
            if channel not in minima or check["margin_m"]<minima[channel]["margin_m"]:
                minima[channel]=witness
            if not check["passes"]:
                failures.append(witness)
    return dict(wall_mm=case["wall_mm"],design_sha256=case["design_sha256"],reference_sha256=case["reference_sha256"],
                reference_run_id=case["reference_run_id"],source_run_sha256=model._digest(expected),
                states=states,states_sha256=model._digest(states),check_count=count,minimum=minima,failures=failures)


def study():
    read=paired.prior.prior.geom.task.postures.prior.load
    source=read(*SOURCE)
    motions=read(*paired.prior.payload.basis.SOURCE)
    refs={c["design_sha256"]:c["rollout"] for c in motions["cases"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(evaluate,source["cases"],[refs[c["design_sha256"]] for c in source["cases"]]))
    result=dict(schema="daedalus.inspection_feedback_geometry.v1",source_sha256=SOURCE[1],motion_sha256=paired.prior.payload.basis.SOURCE[1],
                common_reference_sha256=source["common_reference_sha256"],plant_hz=400,control_hz=20,payload_kg=.25,cases=rows,
                scope="Discrete initial and post-substep states. Ground and nonadjacent stock boxes, vertical pedestal primary, horizontal stock base alternative. No swept volume, adjacent joint components, payload solid, cables, deformation or hardware qualification.")
    return dict(result,content_sha256=paired.prior.prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
