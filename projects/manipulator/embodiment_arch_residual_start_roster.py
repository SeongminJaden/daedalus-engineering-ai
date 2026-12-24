"""Four registered seed postures for the first arch origin; replay only a selected static pass."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_residual_execution as prior
from . import embodiment_shelf_clone_start_roster as seeds

SHA = "4f67244b266a8f8a5fd0356881ed2d17aceafb72dd5b0065176dd7b81063931c"
ARCHIVE = prior.ARCHIVE.with_name("embodiment-arch-residual-start-roster-v1.json")


def audit():
    pin=prior.source.pinned
    old=pin(prior.ARCHIVE,SHA)
    adapt=pin(prior.source.ARCHIVE,prior.SHA)
    historical=pin(seeds.ROSTER,seeds.ROSTER_SHA)
    arm=prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02)
    goal=old["task"]["xyz_m"][0]
    original=old["initialization"]
    seed=original["seed_rad"]
    roster=[("original",seed),*seeds.registered.seeds(seed)]
    names={tuple(x["name"] for x in r["attempts"]) for c in historical["cases"] for r in c["rows"] if r["attempts"]}
    if (names!={tuple(k for k,_ in roster[1:])} or prior.source.bc._digest(arm.model_dump(mode="json"))!=old["design_sha256"]
        or old["adapted_sha256"]!=prior.source.bc._digest(adapt["model"]) or old["sources"][prior.source.ARCHIVE.name]!=prior.SHA
        or old["payload_kg"]!=prior.physics.loaded.MASS or old["limits"]!=prior.LIMITS):
        raise ValueError("Training, design, load or seed roster mismatch")
    measure=prior.physics.schedule.stock_evaluator(arm)
    section=prior.physics.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    limits=old["limits"]
    proto=original["ik"]
    rows=[]
    for name,q0 in roster:
        row=dict(name=name,seed_rad=q0,ik=None,static=None,stock=None,joint_delta_norm_rad=None,
                 checks=dict(seed_limits=bool(arm.within_limits(q0,tol=0.))),passes=False)
        rows.append(row)
        if not row["checks"]["seed_limits"]:
            continue
        ik=prior.source.bc.solve_position(arm,goal,q0,proto["position_tolerance_m"],proto["output_limits_nm"],
                                          proto["iterations_per_seed"],2700.)
        q=ik["retarget_q_rad"]
        residual=math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row["ik"]=ik
        row["checks"].update(position=ik["position_status"]=="reached" and residual<=proto["position_tolerance_m"],
                             travel=bool(arm.within_limits(q,tol=0.)))
        if not all(row["checks"].values()):
            continue
        load=prior.physics.gravity.static_at(arm,section,elbow,np.array(q),old["payload_kg"])
        pairs=measure(dict(q_rad=q,tick=0))["pairs"]
        row.update(static=load,stock=pairs,joint_delta_norm_rad=math.dist(q,seed))
        row["checks"].update(holding=load["torque_nm"]<=limits["torque_cap_nm"],stress=load["stress_pa"]<=limits["stress_limit_pa"],
                             displacement=load["displacement_m"]<=limits["displacement_limit_m"],
                             clearance=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
        row["passes"]=all(row["checks"].values())
    if rows[0]["ik"]!=original["ik"] or rows[0]["stock"]!=original["stock"]["pairs"] or rows[0]["checks"]["clearance"]:
        raise ValueError("Original overlapping state failed to reproduce")
    selected=seeds.select(rows)
    branches=None
    if selected is not None:
        q=next(r["ik"]["retarget_q_rad"] for r in rows if r["name"]==selected)
        branches={k:prior.branch(arm,adapt["model"],k,old["task"]["xyz_m"][:2],q,measure) for k in ("baseline","adapted")}
    return dict(schema="daedalus.arch_residual_start_roster.v1",sources={prior.ARCHIVE.name:SHA,prior.source.ARCHIVE.name:prior.SHA,
                seeds.ROSTER.name:seeds.ROSTER_SHA},**{k:old[k] for k in ("task","baseline_sha256","adapted_sha256","design_sha256",
                "limits","payload_kg","control_hz","plant_hz","kp","kd","periods_per_leg")},rows=rows,selected=selected,
                selection_rule="Smallest solved joint-vector distance to original seed among static passes; roster order breaks ties.",
                original_first_leg_status={k:v[0]["status"] for k,v in old["branches"].items()},
                preparation=None,first_leg_only=branches)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
