"""Fit a family-validated equivariant gain, then execute two shim goals from a commissioned release."""
import math
import numpy as np

from . import embodiment_shim_adapter_exit_replay as old
from . import embodiment_shim_demo_interpolator as demos

RESIDUAL_TOL_M = 1e-10  # Numerical equivalence on ideal synthetic labels, not a performance budget.


def gain(rows):
    denominator=math.fsum(float(x@x) for x,y in rows)
    if denominator<=0:
        raise ValueError("No nonzero training displacement")
    return math.fsum(float(x@y) for x,y in rows)/denominator


def fit(train):
    if ("synthetic_training" not in train["permitted_use"] or
        demos.dataset.digest({k:v for k,v in train.items() if k!="content_sha256"})!=train["content_sha256"]):
        raise ValueError("Training provenance mismatch")
    families={k:[] for k in demos.FAMILIES}
    for episode in train["episodes"]:
        task=episode["task"]
        if task["split"]!="train" or task["family"] not in families:
            raise ValueError("Unexpected training family or split")
        for sample in episode["samples"]:
            x=np.subtract(sample["goal_xyz"],sample["tool_xyz"])
            y=np.asarray(sample["action_m"])
            if x.shape!=(3,) or y.shape!=(3,) or not np.isfinite([x,y]).all() or np.linalg.norm(x)==0:
                raise ValueError("Invalid training example")
            families[task["family"]].append((x,y))
    folds={}
    for heldout,validation in sorted(families.items()):
        if not validation:
            raise ValueError("Missing training family")
        training=[p for k,rows in families.items() if k!=heldout for p in rows]
        k=gain(training)
        folds[heldout]=dict(fitted_gain=k,max_error_m=max(float(np.linalg.norm(k*x-y)) for x,y in validation))
    rows=[p for group in sorted(families) for p in families[group]]
    radii=[float(np.linalg.norm(x)) for x,y in rows]
    body=dict(schema="daedalus.family_checked_equivariant_gain.v1",gain=gain(rows),support_m=[min(radii),max(radii)],
              training_folds=folds,enabled=all(r["max_error_m"]<=RESIDUAL_TOL_M for r in folds.values()),
              validation_tolerance_m=RESIDUAL_TOL_M,training_content_sha256=train["content_sha256"],
              teacher_sha256=train["teacher_sha256"],task_ids=sorted(e["task"]["task_id"] for e in train["episodes"]),
              observation_count=len(rows))
    return dict(body=body,sha256=demos.dataset.digest(body))


def infer(model,tool,goal):
    b=model["body"]
    if demos.dataset.digest(b)!=model["sha256"]:
        raise ValueError("Model integrity mismatch")
    x=np.subtract(goal,tool)
    if x.shape!=(3,) or not np.isfinite(x).all():
        raise ValueError("Invalid displacement")
    r=float(np.linalg.norm(x))
    lo,hi=b["support_m"]
    reason=None if lo<=r<=hi else "outside_training_radius"
    if not b["enabled"]:
        reason="family_validation_failed"
    return dict(radius_m=r,status=reason or "issued",command_m=None if reason else (tool+b["gain"]*x).tolist())


def audit():
    model=fit(demos.load_train())
    # The immutable model above is fitted before accessing any shim task outcome.
    from core.assembly import forward_kinematics
    from . import embodiment_shim_carrier_transfer as donor

    shim=old.pinned(donor.ARCHIVE,old.DONOR_SHA)
    previous=old.pinned(demos.ARCHIVE,old.ADAPTER_SHA)
    geometry=old.pinned(donor.geometry.ARCHIVE,donor.GEOMETRY_SHA)
    setup=old.pinned(donor.payload_trial.ARCHIVE,donor.HEAVY_SHA)
    spec=shim["receipt"]["body"]
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=old.pinned(donor.ARCHIVE.with_name(name),donor.prep.commission.PINS[name])
    bc=donor.source.radial.bc
    arm=donor.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,4.1))
    if (spec["release_sha256"]!=demos.dataset.digest(geometry["release"]) or shim["release"]!=geometry["release"]
            or donor.source.transfer.wall.properties(arm)!=geometry["properties"] or spec["limits"]!=protocol["limits"]
            or spec["task"]["payload_kg"]!=setup["test_payload_kg"]):
        raise ValueError("Release, design, payload or limits changed")
    measure=donor.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    state=geometry["release"]
    legs=[]
    for xyz,ticks,control in zip(spec["goals_mm"],spec["task"]["ticks"],shim["legs"],strict=True):
        row=dict(status="blocked",request=None,decision=None,physical=None)
        legs.append(row)
        if state is None:
            continue
        goal=[v/1000 for v in xyz]
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        req=dict(tool_xyz=tool,goal_xyz=goal)
        # Reuse the exclusion proof only at its exact authenticated query.
        if req!=control["request"] or control["reason"] is not None or state!=control["start"]:
            row.update(status="unassessed_changed_request",request=req)
            state=None
            continue
        action=infer(model,tool,goal)
        row.update(request=req,start_sha256=demos.dataset.digest(state),decision=action)
        if action["command_m"] is None:
            row["status"]="abstained"
            state=None
            continue
        ik=bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            row.update(status="ik_failed",ik=ik)
            state=None
            continue
        run=donor.payload_trial.movement(arm,arm,measure,state,ik["retarget_q_rad"],goal,ticks,
                                         setup["rotor_inertia_kg_m2"],protocol,mass=.2)
        phase,state=donor.design.prior.phase(run,state,ticks,donor.design.prior.MARK)
        row.update(status=phase["status"],physical=phase,clipped_commands=run["clipped_commands"],
                   identical_control_run=run==control["run"], checks=run["checks"],
                   reserve_pass=run["peak_requested_nm"]<=spec["selection_caps"]["requested_nm"] and
                                run["stress_pa"]<=spec["selection_caps"]["stress_pa"],
                   stock_sha256=run["stock_sha256"], full_run_sha256=demos.dataset.digest(run))
    return dict(schema="daedalus.shim_equivariant_sequence.v1",model=model,training_file_sha256=demos.TRAIN_SHA,
                evaluation_source_sha256=old.DONOR_SHA,prior_adapter_sha256=old.ADAPTER_SHA,
                prior_rotated_model_sha256=previous["models"]["rotated"]["sha256"],
                prior_rotated_entry=previous["results"][1]["marks"][0]["predictions"]["rotated"]["status"],
                design_sha256=spec["design_sha256"],release_sha256=spec["release_sha256"],payload_kg=.2,
                commissioning_reused=True,ticks=[16,16],rates_hz=[32,256],legs=legs,
                passed=sum(l["status"]=="passed" for l in legs),required=2,
                split="Shim is excluded from fitting; previously examined fixture motivated adaptation.")


if __name__=="__main__":
    print(demos.dataset.encoded(audit()),end="")
