"""Four achieved pose load refits at the original encoder budgets and reading errors."""
import json
import math

import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_detour_local as local
from . import embodiment_behavior_clone_detour_extension as extension

SOURCE=("embodiment-behavior-clone-detour-extension-v1.json",
        "c8a55a82bdc5ac883a7375bbde6ed47837cd7a65524b2333dd174aa13d857f89")
LOCAL=("embodiment-behavior-clone-detour-local-v1.json",
       "f7df2852953d50db6504e3a11ea2f8f54b0315c2db2a8cc742168ea114d6a278")


def study():
    parent=local.parent
    bias=parent.detour.previous.matched.bias
    env=bias.independent.shared.uncertainty.angles.PAIR.envelope
    load=env.fb.dynamics.load
    released=load(*SOURCE)
    held=load(*extension.SOURCE)
    nominal=load(*local.SOURCE)
    nominal_local=load(*LOCAL)
    if released["source_sha256"]!=extension.SOURCE[1] or nominal_local["source_sha256"]!=local.SOURCE[1]:
        raise ValueError("Different source checkpoints")
    cfg=load(*parent.triples.PARENT)
    channels=cfg["channels"]
    threshold=2*cfg["per_reading_error_nm"]
    original=env.access.loaded.model.source.matched.inputs()[-2]
    arms=[env.access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    rho=env.access.loaded.model.source.DENSITY
    rates=sum(bias.independent.derivative_bounds(a,rho,channels,.3,.1) for a in arms)*len(original.actuated_joints())/2
    cases={}
    for wall,a in zip(("2mm","3mm"),arms,strict=True):
        old=next(r for r in nominal["cases"] if r["trajectory"]==wall and r["offset_deg"]==5)
        release=held["cases"][wall] if wall=="2mm" else released["extended_3mm"]
        if not release["release_eligible"] or release["release_state"]!=release["final_state"]:
            raise ValueError("Missing confirmed detour release")
        if wall=="2mm" and release["release_state"]!=released["reused_2mm"]["release_state"]:
            raise ValueError("Different reused release")
        release_q=release["release_state"]["q_rad"]
        q=[*old["q_rad"][:3],release_q]
        exact=parent.triples.screen(cfg,dict(enumerate({"q_rad":v} for v in q)),[list(range(4))])[0]
        seed=np.array(exact["projection_weights"]).reshape(4,2)
        seed/=max(1.,abs(seed).sum())
        data=[local.prepare(arm,rho,np.array(q)) for arm in arms]
        bounded={}
        for mode,c in old["bounded"].items():
            fixed=mode=="fixed"
            budget=c["prior_radius_deg"]
            radius=math.radians(budget)
            w,steps=local.optimize_weights(data,seed,radius,fixed)
            def margin(rad):
                return float(max(sum(local.adverse(d,s*v,rad,fixed)[1] for d,s in zip(data,(1,-1)))-
                    np.sum(abs(v)*rates)*rad**2-1e-10-threshold for v in (seed,w)))
            full=margin(radius)
            lo,hi=0.,radius
            for _ in range(35):
                mid=(lo+hi)/2
                if margin(mid)>0:
                    lo=mid
                else:
                    hi=mid
            searches=[]
            for fraction in (.95,.999):
                searches.append(bias.search(arms,rho,channels,dict(q_rad=q,witnesses=exact["witnesses"]),
                    threshold,pose_dependent=not fixed,bound_deg=budget,proposal_fraction=fraction))
                if searches[-1]["status"]=="overlap":
                    break
            outcome=searches[-1]["status"]
            if full>0 and outcome=="overlap":
                raise ValueError("Conflicting uncertainty results")
            prior=next(r for r in nominal_local["cases"] if r["trajectory"]==wall and r["mode"]==mode)
            bounded[mode]=dict(budget_deg=budget,status="separated" if full>0 else outcome,
                certified_margin_nm=full,sufficient_radius_deg=budget if full>0 else math.floor(math.degrees(lo)*1e6)/1e6,
                nominal_sufficient_radius_deg=prior["sufficient_radius_deg"],nominal_status=prior["status"],
                searches=searches,cut_count=steps,projection_weights=w.tolist())
        # The final command is issued one control interval before the release observation.
        cmd=release["commands"][-1]
        prior_pose=(release["poses"][-2] if len(release["poses"])>=2 else held["cases"][wall]["poses"][-1])
        if prior_pose["tick"]!=cmd["tick"] or release["poses"][-1]["tick"]!=cmd["tick"]+1:
            raise ValueError("Incorrect issue and release clocks")
        def static(p):
            return joint_torques(a,p,rho,tip_force_n=.25*gravity_vector())[1:3]
        applied=np.array(cmd["applied_nm"])[1:3]
        issue_static=static(prior_pose["q_rad"])
        if not np.allclose(applied-issue_static,cmd["channel_residual_nm"],rtol=0,atol=1e-12):
            raise ValueError("Applied torque and state-matched static torque disagree with source")
        cases[wall]=dict(q_rad=q,release_tick=release["first_end_ticks"]["combined"],exact=exact,
            nominal_margin_nm=old["exact"]["margin_nm"],margin_change_nm=exact["margin_nm"]-old["exact"]["margin_nm"],
            bounded=bounded,release_gravity_250g_nm=static(release_q).tolist(),last_issue_tick=cmd["tick"],
            last_issue_applied_nm=applied.tolist(),last_issue_gravity_250g_nm=issue_static.tolist(),
            last_issue_residual_nm=cmd["channel_residual_nm"],sensor_readings=None)
    return env.fb.bc.seal(dict(schema="daedalus.bc_detour_achieved.v1",source_sha256=SOURCE[1],
        hold_sha256=extension.SOURCE[1],nominal_refit_sha256=local.SOURCE[1],nominal_local_sha256=LOCAL[1],
        channels=channels,reading_error_nm=cfg["per_reading_error_nm"],mass_limits_kg=cfg["mass_limits_kg"],
        center_half_width_m=cfg["center_half_width_m"],cases=cases,
        scope="Only the nominal fourth pose changes to the attained release state. Refit one load per wall "
              "over all eight static readings using the original bounds, angle models and search budgets. "
              "Simulated 250 g gravity predictions at release are separate from the preceding applied "
              "commands. Local guarantees cover all admissible loads. Unresolved searches do not prove separation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
