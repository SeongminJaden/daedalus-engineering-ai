"""Integrate each joint's squared held output torque across the complete arch motion."""
import json
import math
import numpy as np
from . import embodiment_arch_residual_refinement as refine

SOURCE = ("embodiment-arch-residual-refinement-v1.json",
          "869273eeaefbcd4e5418428d1ad313b148842ec1ddfb1736d12016fbf82f917b")


def requirements(run, finish, joints):
    if run["failure"] is not None:
        return dict(status="incomplete",failure=run["failure"],joints=None)
    commands=run["commands"]
    times=np.array([c["time_s"] for c in commands]+[finish])
    spans=np.diff(times)
    tau=np.array([c["applied_nm"] for c in commands])
    if (not len(commands) or times[0]!=0 or not np.all(np.isfinite(times))
            or not np.all(spans>0) or tau.shape!=(len(commands),len(joints)) or not np.all(np.isfinite(tau))):
        raise ValueError("Incomplete or invalid held torque history")
    rows=[]
    for j,name in enumerate(joints):
        witness=int(np.argmax(abs(tau[:,j])))
        effort=float(spans@(tau[:,j]**2))
        rows.append(dict(joint=name,integral_squared_nm2_s=effort,rms_nm=math.sqrt(effort/finish),
                         peak_abs_nm=abs(tau[witness,j]),peak_signed_nm=tau[witness,j],
                         peak_hold_s=times[witness:witness+2].tolist()))
    return dict(status="complete",duration_s=finish,joints=rows,clipped_commands=run["clipped_commands"],
                passing_post_start=sum(s["passes"] is True for s in run["sites"][1:]),passes_all=run["passes_all"])


def study():
    src=refine.prior.base.retime.policy.segments.load(*SOURCE)
    arms=refine.prior.arms()
    cases=[]
    for case in src["cases"]:
        arm=arms[int(case["wall_mm"]==2)]
        if case["design_sha256"]!=refine.prior.bc._digest(arm.model_dump(mode="json")):
            raise ValueError("Unexpected design")
        rows=[]
        for r in case["rates"]:
            run=r["run"]
            rows.append(dict(plant_hz=run["plant_hz"],run_sha256=refine.prior.bc._digest(run),
                             **requirements(run,3*src["segment_s"],[j.name for j in arm.actuated_joints()])))
        cases.append(dict(wall_mm=case["wall_mm"],adapted=case["adapted"],design_sha256=case["design_sha256"],
                          path_sha256=case["path_sha256"],rates=rows))
    return dict(schema="daedalus.arch_drive_duty.v1",source_sha256=SOURCE[1],
                **{k:src[k] for k in ("fit_sha256","checkpoint_sha256","seed_sha256","record_id","task_id","segment_s","split")},
                cases=cases,scope="Squared applied output torque integrated exactly over the archived zero-order holds, "
                "including the short final hold. One simulated movement from initial rest through its final deadline. "
                "No stationary return or repeated-cycle duty, motor losses, thermal model, or vendor rating.")


if __name__=="__main__":
    print(json.dumps(study(),allow_nan=False,indent=2,sort_keys=True))
