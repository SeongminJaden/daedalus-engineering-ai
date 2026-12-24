"""Direct IK and stationary 125 g demands at independent Cartesian sites for two episode designs."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_detour_observed_choice as choice
from . import embodiment_detour_short_loaded as short
from . import embodiment_ik as ik

TARGET_FILE="embodiment-independent-point-transfer-v1.json"
TARGET_SHA="de386d39812cf84a7dac595d7e166a8a2c0648a288c6e3fae623c3e3998f3a12"


def audit():
    root=choice.package.ROOT
    _,episodes=choice.read_verified(root)
    targets=short.loaded.replay.DYNAMICS.paired.bundle.pinned(root/TARGET_FILE,TARGET_SHA)
    unique={}
    for r in targets["rows"]:
        key=r["target_id"]
        goal=r["goal_m"]
        if (key!=ik._digest(["arm_base","m",goal]) or unique.setdefault(key,goal)!=goal):
            raise ValueError("Independent target identity mismatch")
    if len(unique)!=4 or ik._digest(sorted(unique))!=targets["dataset_sha256"]:
        raise ValueError("Incomplete target dataset")
    short_arm,*_=short.sources()
    designs=[]
    for tag,arm in (("nominal",short.loaded.assembly()),("short",short_arm)):
        source,=[r for r in episodes if r["design"]==tag and r["payload_kg"]==.125 and r["deadlines_s"][-1]==4.625]
        if short.loaded.digest(arm.model_dump(mode="json"))!=source["design_sha256"] or any(
            goal in source["goals_m"] for goal in unique.values()):
            raise ValueError("Design mismatch or target overlaps source route")
        seed=source["seed_q_rad"]
        measure=short.schedule.stock_evaluator(arm)
        props=short.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
        elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        limits=source["limits"]
        rows=[]
        for key,goal in unique.items():
            solution=ik.solve_position(arm,goal,seed,.0001,[limits["torque_cap_nm"]]*6,70,2700.)
            row=dict(target_id=key,goal_m=goal,position_status=solution["position_status"],
                     position_error_m=solution["retarget_error_m"],within_limits=solution["within_joint_limits"],
                     iterations=solution["iterations_used"],reach_excess_m=solution["outer_reach_excess_m"],
                     solver_q_rad=solution["retarget_q_rad"],static=None,stock=None,checks=None,passes=False)
            rows.append(row)
            if row["position_status"]!="reached" or not row["within_limits"]:
                continue
            q=np.array(row["solver_q_rad"])
            if math.dist(forward_kinematics(arm,q).tool_position(),goal)>.0001:
                raise ValueError("Independent reached FK disagrees")
            static=short.gravity.static_at(arm,props,elbow,q,.125)
            pairs=measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
            checks=dict(holding=static["torque_nm"]<=limits["torque_cap_nm"],stress=static["stress_pa"]<=limits["stress_limit_pa"],
                        displacement=static["displacement_m"]<=limits["displacement_limit_m"],
                        nonadjacent_stock=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
            row.update(static=static,stock=pairs,checks=checks,passes=all(checks.values()))
        designs.append(dict(design=tag,design_sha256=source["design_sha256"],source_episode=source["episode_id"],
                            episode_source_sha256=source["source_sha256"],seed_q_rad=seed,limits=limits,rows=rows))
    return dict(schema="daedalus.detour_independent_sites.v1",target_file_sha256=TARGET_SHA,
                target_dataset_sha256=targets["dataset_sha256"],episode_package_sha256=choice.DATA_SHA,
                pose_tolerance_m=.0001,iterations_per_seed=70,payload_kg=.125,
                role="reused independent synthetic sites, direct position IK and stationary loading",designs=designs)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
