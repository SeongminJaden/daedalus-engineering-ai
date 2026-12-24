"""Pair default and elbow-reflected IK seeds at the registered independent detour sites."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_abstention_postures as precedent
from . import embodiment_detour_independent_sites as sites

BASE_SHA="4db9b4012b36316735d37abaa0443c574dcd95af4724724028337af0263b9c98"
ARCHIVE=sites.choice.package.ROOT/"embodiment-detour-site-postures-v1.json"


def audit():
    base=sites.audit()
    raw=(json.dumps(base,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
    if sites.choice.package.sha(raw)!=BASE_SHA:
        raise ValueError("Original IK, geometry or gravity results changed")
    short,*_=sites.short.sources()
    designs=[]
    for arm,source in zip((sites.short.loaded.assembly(),short),base["designs"],strict=True):
        if sites.short.loaded.digest(arm.model_dump(mode="json"))!=source["design_sha256"]:
            raise ValueError("Design mismatch")
        seed=dict(precedent.seeds(source["seed_q_rad"]))["elbow_reflected"]
        if not arm.within_limits(seed,tol=0.):
            raise ValueError("Registered alternate seed is outside joint travel")
        measure=sites.short.schedule.stock_evaluator(arm)
        props=sites.short.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
        elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        limits=source["limits"]
        rows=[]
        for original in source["rows"]:
            goal=original["goal_m"]
            solution=sites.ik.solve_position(arm,goal,seed,base["pose_tolerance_m"],[limits["torque_cap_nm"]]*6,
                                             base["iterations_per_seed"],2700.)
            row=dict(target_id=original["target_id"],goal_m=goal,original=original,position_status=solution["position_status"],
                     iterations=solution["iterations_used"],reach_excess_m=solution["outer_reach_excess_m"],
                     q_rad=solution["retarget_q_rad"],error_m=solution["retarget_error_m"],within_limits=solution["within_joint_limits"],
                     static=None,stock=None,checks=None,passes=False)
            rows.append(row)
            if row["position_status"]!="reached" or not row["within_limits"]:
                continue
            q=np.array(row["q_rad"])
            if math.dist(forward_kinematics(arm,q).tool_position(),goal)>base["pose_tolerance_m"]:
                raise ValueError("FK residual exceeds requested tolerance")
            static=sites.short.gravity.static_at(arm,props,elbow,q,base["payload_kg"])
            pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
            checks=dict(holding=static["torque_nm"]<=limits["torque_cap_nm"],stress=static["stress_pa"]<=limits["stress_limit_pa"],
                        displacement=static["displacement_m"]<=limits["displacement_limit_m"],
                        nonadjacent_stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
            row.update(static=static,stock=pairs,checks=checks,passes=all(checks.values()))
        designs.append(dict(**{k:v for k,v in source.items() if k!="rows"},alternate_seed_q_rad=list(seed),rows=rows))
    return dict(schema="daedalus.detour_site_postures.v1",original_report_sha256=BASE_SHA,
                **{k:base[k] for k in ("target_file_sha256","target_dataset_sha256","episode_package_sha256",
                                       "pose_tolerance_m","iterations_per_seed","payload_kg")},
                alternate_seed_rule="negate joint 3 of the original IK seed; all other coordinates equal",designs=designs)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
