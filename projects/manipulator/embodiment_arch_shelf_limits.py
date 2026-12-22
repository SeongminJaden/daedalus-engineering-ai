"""Screen a pinned three-task archive using optional caller-specified beam budgets."""
import argparse
import json
import math
from . import embodiment_arch_shelf_wall as comparison

SOURCE=("embodiment-arch-shelf-wall-v1.json","0fdce2da807805756152e9afb93c8879fb30b1e16c41351b506a9612f4ec1bcc")


def margin(value,limit):
    if limit is not None and (type(limit) not in (int,float) or not math.isfinite(limit) or limit<0):
        raise ValueError("Budget must be a finite nonnegative number")
    if value is not None and (type(value) not in (int,float) or not math.isfinite(value) or value<0):
        raise ValueError("Invalid sampled demand")
    remaining=None if value is None or limit is None else limit-value
    return dict(demand=value,limit=limit,margin=remaining,
                status="unassessed" if remaining is None else "pass" if remaining>=0 else "fail")


def screen(task,clamp_nm,stress_pa=None,deflection_m=None):
    drive=margin(task["peak_requested_nm"],clamp_nm)
    clips=task["clipped_commands"]
    if type(clips) is not int or clips<0:
        raise ValueError("Invalid clipped-command count")
    if drive["status"]!="unassessed" and ((clips>0)!=(drive["status"]=="fail")):
        raise ValueError("Requested peak and observed clipping disagree")
    stress=margin(task["peaks"].get("peak_stress_pa",{}).get("peak_stress_pa"),stress_pa)
    bend=margin(task["peaks"].get("tip_displacement_m",{}).get("tip_displacement_m"),deflection_m)
    failed=task["failure"] is not None
    states=[drive["status"],stress["status"],bend["status"]]
    verdict=("fail" if failed or not task["passes_all"] or clips or "fail" in states else
             "unassessed" if "unassessed" in states else "pass")
    return dict(task_id=task["task_id"],record_id=task["record_id"],family=task["family"],origin_m=task["origin_m"],
                feedback_sha256=task["feedback_sha256"],deadline_pass=task["passes_all"],failure=task["failure"],
                clipped_commands=clips,drive_nm=drive,root_stress_pa=stress,tip_deflection_m=bend,sampled_status=verdict)


def study(stress_pa=None,deflection_m=None):
    load=comparison.paired.middle.prior.base.retime.policy.segments.load
    src=load(*SOURCE)
    return dict(schema="daedalus.arch_shelf_limits.v1",source_sha256=SOURCE[1],
                design_sha256=src["design_sha256"],checkpoint_sha256=src["checkpoint_sha256"],split=src["split"],
                limits_basis="Caller-supplied scenario budgets; omitted structural limits remain unassessed.",
                tasks=[screen(t,src["clamp_nm"],stress_pa,deflection_m) for t in src["tasks"]],
                scope="Registered actuator clamp and sampled beam maxima on existing simulations. "
                      "No material allowable, hardware rating, intersample or thermal guarantee.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--stress-pa",type=float)
    cli.add_argument("--deflection-m",type=float)
    args=cli.parse_args()
    print(json.dumps(study(args.stress_pa,args.deflection_m),indent=2,sort_keys=True,allow_nan=False))
