"""Evaluate a pre-existing four-seed roster for the nominal shelf start, at rest."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_abstention_postures as registered
from . import embodiment_shelf_clone_matched_start as prior

SOURCE_SHA = "6229e159501bc1b89eb1137ab791bc32c985db60831b2f3c4b79e340d5396c5d"
ROSTER = prior.ARCHIVE.with_name("embodiment-arch-abstention-postures-v1.json")
ROSTER_SHA = "ce98967cb2135aa40d7fd32b49d3d5265728d044bd517b5b66176618db0b70ca"
ARCHIVE = prior.ARCHIVE.with_name("embodiment-shelf-clone-start-roster-v1.json")


def select(rows):
    passing = [row for row in rows if row["passes"]]
    return min(passing,key=lambda r:r["joint_delta_norm_rad"])["name"] if passing else None


def audit():
    pin = prior.first.source.prior.bundle.pinned
    source = pin(prior.ARCHIVE,SOURCE_SHA)
    historical = pin(ROSTER,ROSTER_SHA)
    origin = source["common_seed_rad"]
    roster = [("original",origin),*registered.seeds(origin)]
    archived_names = {tuple(a["name"] for a in r["attempts"]) for c in historical["cases"]
                      for r in c["rows"] if r["attempts"]}
    if archived_names != {tuple(name for name,_ in roster[1:])}:
        raise ValueError("Unregistered seed roster")
    seq = prior.sequence
    arm = seq.loaded.assembly()
    target = source["initialization"]["target_tcp_m"]
    limits = source["limits"]
    if seq.loaded.digest(arm.model_dump(mode="json"))!=source["nominal_design_sha256"] or source["payload_kg"]!=.125:
        raise ValueError("Different model or load")
    measure = seq.sites.short.schedule.stock_evaluator(arm)
    section = seq.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    rows=[]
    for name,seed in roster:
        row=dict(name=name,seed_rad=seed,ik=None,pose_sha256=None,joint_delta_norm_rad=None,
                 static=None,stock=None,passes=False,checks=dict(seed_limits=bool(arm.within_limits(seed,tol=0.))))
        rows.append(row)
        if not row["checks"]["seed_limits"]:
            continue
        ik=seq.sites.ik.solve_position(arm,target,seed,.0001,[4.]*6,70,2700.)
        row["ik"]=ik
        q=ik["retarget_q_rad"]
        residual=math.dist(forward_kinematics(arm,q).tool_position(),target)
        row["checks"].update(position=ik["position_status"]=="reached" and residual<=.0001,
                             joint_limits=bool(arm.within_limits(q,tol=0.)))
        if not all(row["checks"].values()):
            continue
        load=seq.sites.short.gravity.static_at(arm,section,elbow,np.array(q),source["payload_kg"])
        pairs=measure(dict(q_rad=q,tick=0))["pairs"]
        row.update(static=load,stock=pairs,joint_delta_norm_rad=math.dist(origin,q),
                   pose_sha256=seq.loaded.digest([source["nominal_design_sha256"],q]))
        row["checks"].update(holding=load["torque_nm"]<=limits["torque_cap_nm"],
                             stress=load["stress_pa"]<=limits["stress_limit_pa"],
                             displacement=load["displacement_m"]<=limits["displacement_limit_m"],
                             clearance=len(pairs)==10 and all(p["status"]=="positive_gap" for p in pairs))
        row["passes"]=all(row["checks"].values())
    original=rows[0]
    if (original["ik"]!=source["initialization"]["ik"] or original["static"]["holding_nm"]!=source["initialization"]["loaded_gravity_only_nm"]
        or original["checks"]["clearance"]):
        raise ValueError("Original matched-start witness differs from archive")
    return dict(schema="daedalus.shelf_clone_start_roster.v1",sources={prior.ARCHIVE.name:SOURCE_SHA,ROSTER.name:ROSTER_SHA},
                **{k:source[k] for k in ("source_task_id","source_record_id","policy_sha256","nominal_design_sha256","payload_kg","common_seed_rad","split","limits")},
                target_m=target,seed_protocol=historical["seed_protocol"],rows=rows,selected=select(rows),
                selection_rule="Minimum joint-vector distance from original joint start among complete passes; roster order breaks ties.",
                original_sequence_pass=source["sequence_pass"],transition=None,simulation=None)


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
