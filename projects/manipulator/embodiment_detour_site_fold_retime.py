"""One predeclared uniform timing change from two to three seconds on the wrist fold."""
import json
import numpy as np
from . import embodiment_detour_site_via_timed as prior

SOURCE=prior.ARCHIVE
SHA="35578c271625a0405f2f563053db3559e9aefba6e933535e4fa070e2e0987af5"
ARCHIVE=SOURCE.with_name("embodiment-detour-site-fold-retime-v1.json")
PERIODS=(36,60)


def effort(run):
    commands=[s["command"] for s in run["trace"] if s["command"]]
    tau=np.asarray([c["applied_nm"] for c in commands])
    return dict(commands=len(commands),clipped_commands=run["clipped_commands"],
                per_joint_rms_applied_nm=np.sqrt(np.mean(tau*tau,axis=0)).tolist(),
                total_squared_applied_nm2_s=float(np.sum(tau*tau)/32) if run["completed"] else None)


def audit():
    short=prior.via.direct.postures.sites.short
    loaded=short.loaded
    pin=loaded.replay.DYNAMICS.paired.bundle.pinned
    source=pin(SOURCE,SHA)
    control,=[r for r in source["runs"] if r["name"]=="wrist_fold_one"]
    arm,*_=short.sources()
    knots=control["knots"]
    start=control["run"]["trace"][0]
    if (source["source_sha256"]!=prior.SHA or source["design_sha256"]!=loaded.digest(arm.model_dump(mode="json"))
        or source["periods"]!=[24,40] or source["deadline_s"]!=2 or source["payload_kg"]!=loaded.MASS
        or (source["controller_hz"],source["plant_hz"],source["kp"],source["kd"])!=(32,256,36.,12.)
        or source["limits"]["torque_cap_nm"]!=4 or start["q_rad"]!=knots[0] or start["qd_rad_s"]!=[0.]*6):
        raise ValueError("Unmatched control geometry, load, clock, gains or starting state")
    ref=[dict(time_s=t/32,reference_q_rad=loaded.reference(knots,PERIODS,t)[0].tolist()) for t in range(sum(PERIODS)+1)]
    run,beam=loaded.phase(arm,np.array(start["q_rad"]),np.array(start["qd_rad_s"]),knots,PERIODS,
                          source["goal_m"],ref,source["limits"])
    measure=short.schedule.stock_evaluator(arm)
    stock=[measure(s) for s in run["trace"]]
    clear=all(len(t["pairs"])==10 and all(p["status"]=="positive_gap" for p in t["pairs"]) for t in stock)
    checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                sampled_stock_clear=clear if run["completed"] or not clear else None)
    old_tick=64
    old_error=run["trace"][old_tick]["task_error_m"] if len(run["trace"])>old_tick else None
    return dict(schema="daedalus.detour_site_fold_retime.v1",control_sha256=SHA,knots=knots,periods=PERIODS,deadline_s=3.,
                **{k:source[k] for k in ("design_sha256","episode_source_sha256","goal_m","target_id","payload_kg",
                                         "controller_hz","plant_hz","kp","kd","limits")},
                control=dict(reference_sha256=control["reference_sha256"],periods=source["periods"],deadline_s=source["deadline_s"],
                             metrics=control["metrics"],checks=control["checks"],effort=effort(control["run"]),passes=control["passes"]),
                original_deadline_error_m=old_error,original_deadline_pass=old_error<=source["limits"]["goal_limit_m"]
                if old_error is not None else None,reference_sha256=loaded.digest(ref),run=run,beam=beam,stock=stock,
                metrics=short.parent.metrics(run,beam),effort=effort(run),checks=checks,passes=all(v is True for v in checks.values()))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
