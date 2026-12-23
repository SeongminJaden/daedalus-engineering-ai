"""Gravity-only holding demand at archived converged, position-only IK postures.

Minima and maxima compare the thirteen deterministic seeds independently per target.
Peak joint means the largest absolute component of signed holding torque. The outside
reach control retains its refusal and has no holding-demand estimate. No external
wrench, payload, motion, actuator rating or physical feasibility is evaluated.
"""
import hashlib
import json
import math
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_seed_sensitivity as prior

SOURCE="embodiment-seed-sensitivity-v1.json"
SHA="2b76bf77827b1d241ec0d4bfa7121c5f9b33527daa26c28ed95e6552c4b8e8bc"
DENSITY=2700.


def assess(arm,names,r):
    result=r["result"]
    if r["status"]!=result["position_status"]:
        raise ValueError("Inconsistent IK status")
    if r["status"]!="reached":
        return None
    q=result["retarget_q_rad"]
    err=math.dist(forward_kinematics(arm,q).tool_position(),r["target_m"])
    if not arm.within_limits(q,tol=0.) or err>result["position_tolerance_m"]:
        raise ValueError("Archived reached posture fails verification")
    tau=joint_torques(arm,q,DENSITY).tolist()
    if any(abs(a-b)>1e-12 for a,b in zip(tau,result["static_holding_torque_nm"],strict=True)):
        raise ValueError("Gravity recomputation disagrees with the source")
    j=max(range(len(tau)),key=lambda i:abs(tau[i]))
    return dict(q_rad=q,q_sha256=prior._digest(q),signed_nm=tau,peak_joint=names[j],
                peak_signed_nm=tau[j],peak_abs_nm=abs(tau[j]))


def study():
    raw=(prior.DATA/SOURCE).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("Unexpected seed sensitivity archive")
    p=json.loads(raw)
    arm=prior.build_arm()
    identity=prior._digest(arm.model_dump(mode="json"))
    if p["design_sha256"]!=identity or p["source_sha256"]!=prior.SOURCE_SHA256:
        raise ValueError("Unexpected arm or upstream target identity")
    names=[j.name for j in arm.actuated_joints()]
    rows=[]
    for r in p["rows"]:
        if r["design_sha256"]!=identity or r["target_id"]!=prior._digest(["arm_base","m",r["target_m"]]):
            raise ValueError("Mismatched design or target")
        hold=assess(arm,names,r)
        rows.append(dict(**{k:r[k] for k in ("ordinal","seed_id","changed_joint","sign","target_id","target_m","status")},
                         source_row_sha256=prior._digest(r),assessment="assessed" if hold else "unassessed",holding=hold))
    summaries=[]
    for target in p["baseline_rows"]:
        cohort=[r for r in rows if r["target_id"]==target["target_id"]]
        valid=[r for r in cohort if r["holding"]]
        summary=dict(target_id=target["target_id"],target_m=target["target_m"],assessed=len(valid),
                     unassessed=len(cohort)-len(valid),peak_range_nm=None,joint_signed_ranges_nm=None)
        if valid:
            low,high=[fn(valid,key=lambda r:r["holding"]["peak_abs_nm"]) for fn in (min,max)]
            l,h=[r["holding"]["peak_abs_nm"] for r in (low,high)]
            summary.update(peak_range_nm=[l,h],spread_nm=h-l,min_seed_id=low["seed_id"],max_seed_id=high["seed_id"],
                           joint_signed_ranges_nm=[[min(v),max(v)] for v in zip(*(r["holding"]["signed_nm"] for r in valid),strict=True)])
        summaries.append(summary)
    return dict(schema="daedalus.seed_gravity.v1",sources={SOURCE:SHA,prior.SOURCE:p["source_sha256"]},scope=__doc__,
                design_sha256=identity,original_target_set_sha256=p["target_set_sha256"],seed_step_rad=p["seed_step_rad"],
                seeds=p["seeds"],joint_names=names,gravity_base_m_s2=gravity_vector().tolist(),density_kg_m3=DENSITY,
                payload_kg=0.,rows=rows,summaries=summaries)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
