"""Signed torque decomposition of archived commands issued at the two early deadlines."""
import json
import numpy as np

from . import embodiment_development_policy_deadline_diagnostic as diagnostic

replay = diagnostic.replay
SOURCE = ("embodiment-development-policy-deadline-diagnostic-v1.json",
          "3817778a7c061bb909e01d4d7191f2288d2d8ca74ec53908e7bf71b9db53931e")


def components(matrix,bias,ar,eq,ev,kp,kd):
    ff = bias + matrix @ ar
    p = matrix @ (kp*eq)
    d = matrix @ (kd*ev)
    return ff,p,d


def inspect(arm, row, ref, kp, kd):
    q,v = map(np.array,(row["q_rad"],row["qd_rad_s"]))
    qr,vr,ar = ref
    eq,ev = qr-q,vr-v
    plant = replay.plant
    pm,pg,pv = plant.terms(arm,q,v,replay.LOAD)
    matrix = plant.mass_matrix(arm,q,2700.) + pm
    bias = plant.coriolis_matrix(arm,q,v,2700.)@v + plant.gravity_torques(arm,q,2700.) + pg + pv
    ff,p,d = components(matrix,bias,ar,eq,ev,kp,kd)
    requested = ff+p+d
    applied = replay.command(requested)
    old = row["command"]
    request_diff = max(abs(requested-old["requested_nm"]))
    applied_diff = max(abs(np.asarray(applied["applied_nm"])-old["applied_nm"]))
    if max(request_diff,applied_diff)>1e-10 or applied["clipped_joints"]!=old["clipped_joints"]:
        raise ValueError("Reconstructed signed command or clipping differs from archive")
    return dict(q_ref_rad=qr.tolist(),qd_ref_rad_s=vr.tolist(),qdd_ref_rad_s2=ar.tolist(),
                reference_minus_actual_q_rad=eq.tolist(),reference_minus_actual_qd_rad_s=ev.tolist(),
                feedforward_nm=ff.tolist(),proportional_nm=p.tolist(),derivative_nm=d.tolist(),
                requested_nm=requested.tolist(),applied_nm=applied["applied_nm"],clipped_joints=applied["clipped_joints"],
                max_request_difference_nm=request_diff,max_applied_difference_nm=applied_diff)


def study():
    load = replay.budget.load
    diag = load(*SOURCE)
    runs = load(*diagnostic.SOURCE)
    motions = load(*replay.SOURCE)
    if diag["source_sha256"]!=diagnostic.SOURCE[1] or runs["source_sha256"]!=replay.SOURCE[1]:
        raise ValueError("Unverified archives")
    ticks = runs["deadline_ticks"]
    entries = load(*replay.budget.ENTRY)["cases"]
    cases = []
    for c in runs["cases"]:
        def same(other):
            return (c["design_sha256"],c["policy"])==(other["design_sha256"],other["policy"])
        motion, = filter(same,motions["results"])
        score, = filter(same,diag["cases"])
        source, = [e for e in entries if e["rollout"][0]["design_sha256"]==c["design_sha256"]]
        bc=replay.budget.bc
        arm=bc._changed_forearm_length(bc.build_arm(),source["forearm_change_m"])
        knots=[s["q_rad"] for s in motion["samples"] if s["index"]==0]+[motion["samples"][-1]["q_rad"]]
        if (bc._digest(knots)!=c["knots_sha256"] or score["knots_sha256"]!=c["knots_sha256"] or
                bc._digest(arm.model_dump(mode="json"))!=c["design_sha256"]):
            raise ValueError("Changed knot or plant")
        records=[]
        for r in c["runs"]:
            scored, = [s for s in score["runs"] if s["plant_hz"]==r["plant_hz"]]
            states = {s["tick"]:s for s in r["rows"]}
            for i in (1,2):
                tick=ticks[i]
                site=scored["sites"][i]
                if site["tick"]!=tick:
                    raise ValueError("Changed diagnostic clock")
                row=states.get(tick)
                terms=None
                if row is not None and row["command"] is not None:
                    if site["tracking"] is None or abs(row["reference_error_m"]-site["tracking"]["tracking_error_m"])>1e-12:
                        raise ValueError("Changed tracking evidence")
                    ref=replay.motion.quintic(np.array(knots[i]),np.array(knots[i+1]),0.,(ticks[i+1]-tick)/replay.CLOCK)
                    terms=inspect(arm,row,ref,runs["kp"],runs["kd"])
                records.append(dict(tick=tick,time_s=tick/replay.CLOCK,plant_hz=r["plant_hz"],terms=terms))
        cases.append(dict(design_sha256=c["design_sha256"],forearm_length_m=c["forearm_length_m"],policy=c["policy"],
                          joint_order=[j.name for j in arm.actuated_joints()],knots_sha256=c["knots_sha256"],records=records))
    return dict(schema="daedalus.inspection_policy_deadline_commands.v1",diagnostic_sha256=SOURCE[1],
                replay_sha256=diagnostic.SOURCE[1],motion_sha256=replay.SOURCE[1],split=runs["split"],
                trajectory_group_id=runs["trajectory_group_id"],teacher_sha256=runs["teacher_sha256"],
                checkpoint_sha256=runs["checkpoint_sha256"],payload_kg=runs["payload_kg"],kp=runs["kp"],kd=runs["kd"],
                cases=cases,scope="Observed-state feedforward includes inertial reference acceleration, gravity and velocity bias. "
                "P and D terms use the full coupled loaded mass matrix. Commands are issued after the scored state and act "
                "on the following interval. The decomposition cannot attribute the preceding tracking error to any term.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
