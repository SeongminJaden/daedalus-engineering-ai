"""Refine the 3 mm arch replay only; preserve the reference and 40 Hz command clock."""
from concurrent.futures import ProcessPoolExecutor
import json
from . import embodiment_arch_middle_wall as middle

prior = middle.prior
beam = middle.duty.refine.beam
SOURCE = ("embodiment-arch-middle-wall-v1.json",
          "7ddd22513078eb75f307a5a37eb49a032987fbb4059f1e8cdd3ee4eb4fcf2be9")


def evaluate(job):
    group,trial,dt = job
    arm = prior.dyn.arch.wall.section_arm(prior.arms()[0],(50,70,3))
    baseline, = (c for c in group["cases"] if c["wall_mm"]==3)
    if (middle.digest(arm.model_dump(mode="json"))!=baseline["design_sha256"]
            or middle.digest(middle.motion(trial))!=group["motion_sha256"]
            or middle.digest(group["middle_wall_run"])!=baseline["run_sha256"]):
        raise ValueError("Changed 3 mm design, knots or baseline")
    run = prior.base.replay(arm,trial,dt,1600,hold_acceleration=beam.slowing.shelf.position.position_acceleration)
    old=group["middle_wall_run"]
    if ([s["time_s"] for s in run["sites"]]!=[s["time_s"] for s in old["sites"]]
            or [c["time_s"] for c in run["commands"]]!=[c["time_s"] for c in old["commands"]][:len(run["commands"])]):
        raise ValueError("Control or deadline clocks differ")
    trace=beam.replay(arm,trial,dt,run,beam.section(arm))
    effort=middle.duty.requirements(run,3*dt,[j.name for j in arm.actuated_joints()])
    return dict(adapted=group["adapted"],motion_sha256=group["motion_sha256"],baseline=baseline,
                endpoint_context_800_hz=[c for c in group["cases"] if c["wall_mm"]!=3],
                run=run,run_sha256=middle.digest(run),effort=effort,peaks=trace["peaks"],
                trace_sha256=middle.digest(trace),sample_count=len(trace["samples"]),
                max_elbow_residual_nm=trace["max_elbow_residual_nm"])


def study():
    load=prior.base.retime.policy.segments.load
    src=load(*SOURCE)
    refs=load(*middle.SOURCE)
    if src["source_sha256"]!=middle.SOURCE[1] or (prior.base.CONTROL_HZ,prior.base.fb.KP,prior.base.fb.KD)!=(40,36,12):
        raise ValueError("Changed parent or controller")
    jobs=[(g,middle.paired(refs["cases"],g["adapted"])[1]["path"],src["segment_s"]) for g in src["groups"]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        results=list(pool.map(evaluate,jobs))
    return dict(schema="daedalus.arch_middle_refinement.v1",sources=dict([SOURCE,middle.SOURCE]),
                **{k:src[k] for k in ("record_id","task_id","seed_sha256","checkpoint_sha256","fit_sha256",
                                       "origin_m","segment_s","adapter_contract_sha256","split")},
                control_hz=40,plant_hz=1600,cases=results,scope="One synthetic held-out translation. Two sampled plant "
                "grids for the 3 mm arm; no continuous-time error bound or structural allowable.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
