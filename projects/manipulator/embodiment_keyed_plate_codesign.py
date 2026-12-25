"""Joint drive and clock selection on clip-seat development followed by sealed plate evaluation."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_bayonet_wall_commission_retime as prep
from . import embodiment_ordered_drive_panel as panel

source=panel.source
SHA="a4d0d21a85e1e3c35970a0b566b3eba78cf04d5590f6f75796fcdf69f9dee820"
ARCHIVE=panel.ARCHIVE.with_name("embodiment-keyed-plate-codesign-v1.json")
SPEC=dict(development="clip_seat",evaluation="keyed_locating_plate",goals_m=[[.451,.173,.033],[.459,.181,.028]],
          duration_ticks=[16,24],rule="shortest completed schedule then smallest mass then drive ID",
          budgets={"registered":[1.3,4.,1.], "torque_reserved":[1.3,3.5,1.5],"light_reserved":[1.2,3.5,1.5]})


def eligible(case,budget):
    mass_cap,torque_cap,deadline=budget
    return (len(case["legs"])==2 and all(r["status"]=="passed" and r["run"]["peak_requested_nm"]<=torque_cap
                for r in case["legs"]) and case["mass_kg"]<=mass_cap and 2*case["ticks"]/32<=deadline)


def choose(cases,budget):
    keys=[k for k,v in cases.items() if eligible(v,budget)]
    return min(keys,key=lambda k:(cases[k]["ticks"],cases[k]["mass_kg"],k),default=None)


def audit():
    pin=source.radial.previous.pinned
    dev=pin(panel.ARCHIVE,SHA)
    _,_,matched,trained,face=panel.focus.gasket.sealed_inputs()
    docs={n:pin(ARCHIVE.with_name(n),h) for n,h in face["sources"].items()}
    known=[{"goal_m":g} for d in docs.values() for g in d.get("goals",[]) if panel.axis.edge.coordinates(g)]
    history=[pin(panel.development.collar.experiment.ARCHIVE,panel.development.collar.RESULT_SHA),
             pin(panel.focus.ARCHIVE,panel.history.FOCUS_SHA),pin(panel.focus.gasket.ARCHIVE,panel.focus.pooled.gasket.RESULT_SHA),
             pin(panel.parent.ARCHIVE,panel.cable.mark.TASK_SHA),pin(panel.cable.parent.ARCHIVE,panel.cable.SHA),
             pin(panel.cable.ARCHIVE,"1e56a4ac03c7466853be2dc0eaadb5f91a41abeae4fdd6ab22eb1d0886ddf61c")]
    bank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history])
    if source.digest(bank)!=dev["bank_sha256"] or trained["model_sha256"]!=dev["policy_sha256"] or face["limits"]!=dev["limits"]:
        raise ValueError("Development policy, limits or exclusions mismatch")
    evalbank=panel.axis.edge.exclusions([*docs.values(),known,matched,trained,face,*history,dev])
    for g in SPEC["goals_m"]:
        if any(np.allclose(g,h,atol=1e-12,rtol=0) for h in evalbank[0]):
            raise ValueError("Repeated evaluation target")
        panel.cube.separation(trained["train_rows"],g)
    arm=source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,3.5))
    props=source.transfer.wall.properties(arm)
    measure=panel.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=dict(pin(ARCHIVE.with_name(name),prep.commission.PINS[name]),limits=dev["limits"])
    def sequence(part,ticks,goals,excluded):
        identity=dev["cases"][part]["identity"]
        start=dev["cases"][part]["families"]["clip_seat"]["legs"][0]["start"]
        if identity["arm_sha256"]!=props["design_sha256"] or source.digest(start)!=identity["start_sha256"]:
            raise ValueError("Different arm or release")
        state=start
        legs=[]
        for goal in goals:
            row=dict(start=state,goal_m=goal,status="blocked",run=None,decision=None,ik=None)
            legs.append(row)
            if state is None:
                continue
            tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            row["request"]=dict(tool_xyz=tool,goal_xyz=goal)
            try:
                panel.axis.edge.reject_overlap(goal,tool,excluded)
                row["spacing"]=panel.cube.separation(trained["train_rows"],goal,np.subtract(goal,tool))
            except ValueError as exc:
                row.update(status="excluded",reason=str(exc))
                state=None
                continue
            decision=panel.axis.learned.adapter.infer(docs[source.radial.ARCHIVE.name]["model"],
                         docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
            decision=panel.axis.learned.infer(decision,docs[panel.axis.learned.ARCHIVE.name]["model"],tool,goal)
            ext=panel.axis.learned.infer(decision,docs[panel.axis.ARCHIVE.name]["model"],tool,goal)
            if ext is not decision and ext["command_m"] is not None:
                ext=dict(ext,branch="axis_augmented_linear")
            decision=panel.cube.extend(ext,trained["model"],tool,goal)
            row.update(status="abstained",decision=decision)
            if decision["command_m"] is None:
                state=None
                continue
            ik=source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
            row.update(status="ik_failed",ik=ik)
            if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
                state=None
                continue
            run=prep.movement(arm,measure,state,ik["retarget_q_rad"],goal,ticks,identity["inertia_kg_m2"],protocol)
            gates={k:run["checks"][k] for k in ("completed","unclipped","stock","stress_pa","displacement_m","tracking")}
            passed=all(v is True for v in gates.values())
            row.update(status="passed" if passed else "failed",gates=gates,run=run)
            state=prep.baseline.parity.state(run["trace"][-1]) if passed else None
        return dict(part=part,ticks=ticks,mass_kg=identity["mass_kg"],legs=legs)
    development={}
    for part,c in dev["cases"].items():
        old=c["families"][SPEC["development"]]["legs"]
        development[part+"/16"]=dict(part=part,ticks=16,mass_kg=c["identity"]["mass_kg"],
                legs=[dict(status=r["status"],goal_m=r["goal_m"],run=(r["outcome"] or {}).get("run")) for r in old])
        development[part+"/24"]=sequence(part,24,panel.FAMILIES[SPEC["development"]],bank)
    picks={k:choose(development,b) for k,b in SPEC["budgets"].items()}
    seal=source.digest([SHA,SPEC,picks,source.digest(development)])
    evaluation={}
    for key in sorted({v for v in picks.values() if v}):
        c=development[key]
        evaluation[key]=sequence(c["part"],c["ticks"],SPEC["goals_m"],evalbank)
    scores={k:"abstained" if key is None else "passed" if eligible(evaluation[key],SPEC["budgets"][k]) else "failed"
            for k,key in picks.items()}
    return dict(schema="daedalus.keyed_plate_codesign.v1",source_sha256=SHA,protocol=SPEC,policy_sha256=dev["policy_sha256"],
                training_sha256=dev["training_sha256"],identities={k:v["identity"] for k,v in dev["cases"].items()},
                limits=dev["limits"],development=development,picks=picks,seal_sha256=seal,evaluation=evaluation,scores=scores,
                evaluation_bank_sha256=source.digest(evalbank))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
