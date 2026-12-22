"""Transfer the 3 mm wall to a second arch translation using archived 2 mm controls."""
from concurrent.futures import ProcessPoolExecutor
import json
from . import embodiment_arch_middle_wall as middle

prior = middle.prior
SOURCE = prior.dyn.SOURCE
ORIGIN_M = [.45,.20,.03]


def evaluate(job):
    route,name,control = job
    trial=route["policies"][name]
    ref,thin=prior.arms()
    wall=prior.dyn.arch.wall.section_arm(ref,(50,70,3))
    dt=control["segment_s"]
    if (route["target_base_m"][0]!=ORIGIN_M or route["split"]!="held_out" or control["policy"]!=name
            or control["record_id"]!=route["record_id"] or control["task_id"]!=route["task_id"]
            or control["shape"]!="50x70x2" or control["design_sha256"]!=middle.digest(thin.model_dump(mode="json"))
            or route["design_sha256"]!=middle.digest(ref.model_dump(mode="json"))
            or middle.digest(trial)!=control["reference_sha256"] or middle.digest(control["run"])!=control["feedback_sha256"]
            or dt!=2*route["retiming"][name]["minimum_common_segment_s"]):
        raise ValueError("Mismatched policy, origin, reference arm, endpoint control or timing")
    new=prior.dyn.simulate(wall,trial,dt,0.)
    old=control["run"]
    if [s["time_s"] for s in new["sites"]]!=[s["time_s"] for s in old["sites"]]:
        raise ValueError("Unpaired deadlines")
    cases=[]
    for thickness,arm,run,peaks in ((2,thin,old,control["structural"]["peaks"]),(3,wall,new,new["peaks"])):
        cases.append(dict(wall_mm=thickness,design_sha256=middle.digest(arm.model_dump(mode="json")),
                          run_sha256=middle.digest(run),sites=run["sites"],peaks=peaks,
                          effort=middle.duty.requirements(run,3*dt,[j.name for j in arm.actuated_joints()])))
    return dict(policy=name,reference_sha256=control["reference_sha256"],control_sha256=middle.digest(control),
                segment_s=dt,source_timing=route["retiming"][name],cases=cases,new_run=new,
                four_mm=dict(design_sha256=route["design_sha256"],status="unassessed",run=None,
                             reason="Reference knots and sampled retiming only; no corresponding archived feedback run."))


def study():
    src=prior.base.retime.policy.segments.load(*SOURCE)
    route,=(r for r in src["references"] if r["target_base_m"][0]==ORIGIN_M)
    jobs=[]
    for name in ("teacher","clone"):
        control,=(c for c in src["runs"] if c["record_id"]==route["record_id"] and c["shape"]=="50x70x2" and c["policy"]==name)
        jobs.append((route,name,control))
    with ProcessPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(evaluate,jobs))
    return dict(schema="daedalus.arch_origin_wall.v1",source_sha256=SOURCE[1],source_protocol_sha256=src["protocol_sha256"],
                teacher_sha256=src["teacher_sha256"],checkpoint_sha256=src["checkpoint_sha256"],
                record_id=route["record_id"],task_id=route["task_id"],origin_m=ORIGIN_M,split=route["split"],
                seed_rad=src["protocol"]["ik"]["seed_rad"],seed_sha256=middle.digest(src["protocol"]["ik"]["seed_rad"]),
                gains=[36,12],control_hz=40,plant_hz=800,payload_kg=0,results=results,
                scope="One previously evaluated synthetic arch translation; matched rigid-body plant/controller for each wall. "
                      "Per-policy schedule shared between walls. Sampled instantaneous forearm bending, no strength allowance "
                      "or continuous/integration convergence guarantee.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
