"""Commissioned section choice with explicit policy coverage and unobserved physical outcomes."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_offset_bore_lessons as lessons

prior, io, source, gate, sim = lessons.prior, lessons.io, lessons.source, lessons.gate, lessons.sim
sections = prior.parent.aspect.SECTIONS
FAMILIES = ("guide_rail", "clip_tower", "offset_bore")


def select(rows, identities, required):
    """Require every requested goal to be issued, allowed and physically successful."""
    if not required or len(required) != len(set(required)):
        raise ValueError("Expected distinct required marks")
    choices = {}
    for section, identity in identities.items():
        by_mark = {}
        for row in rows:
            if row["section"] == section:
                key = (row["family"],row["index"])
                if key in by_mark:
                    raise ValueError("Duplicate design goal")
                by_mark[key] = row
        reasons = []
        for key in required:
            row = by_mark.get(key)
            if row is None:
                reason = "missing_evidence"
            elif row["status"] == "abstained":
                reason = "policy_abstained"
            elif row["status"] != "issued" or row["passed"] is None or not row["trace_sha256"]:
                reason = "unassessed"
            elif row["passed"] is False:
                reason = "observed_physical_failure"
            elif row["allowed"] is not True:
                reason = "withheld_by_gate"
            elif row["passed"] is True:
                continue
            else:
                reason = "unassessed"
            reasons.append(dict(family=key[0],index=key[1],reason=reason))
        choices[section] = dict(mass_kg=identity["identity"]["mass_kg"], blockers=reasons)
    feasible = sorted((s for s,v in choices.items() if not v["blockers"]),key=lambda s:(choices[s]["mass_kg"],s))
    return dict(required=required,candidates=choices,feasible=feasible,selected=feasible[0] if feasible else None)


def audit():
    calibrated, clip, rail, bore, drawer, cable, prep = map(io.pinned, (prior.parent.CALIBRATION,
        prior.parent.aspect.PRIOR, prior.parent.aspect.RAIL, lessons.EVALUATION, gate.DRAWER, gate.prior.CABLE, source.parent.PREP))
    nominal, aspect = map(io.pinned,(source.NOMINAL,prior.dev.ASPECT))
    p = clip["protocol"]
    ids = calibrated["designs"]
    for s,d in zip(sections,(nominal,aspect),strict=True):
        if (ids[s] != dict(identity=d["identity"],release_sha256=io.digest(d["release"])) or
                any(d[k] != p[k] for k in ("limits","payload_kg","rates_hz","caps"))):
            raise ValueError("Different donor state or physical gates")
    if (p["design"] != nominal["identity"] or p["release_sha256"] != ids[sections[0]]["release_sha256"]
            or ids != bore["protocol"]["designs"] or p["policy_sha256"] != calibrated["policy_sha256"]
            or calibrated["policy_sha256"] != bore["protocol"]["policy_sha256"] or p["policy_sha256"] != cable["model"]["sha256"]
            or rail["model_sha256"] != p["policy_sha256"] or p["limits"] != prep["limits"] or p["task"]["ticks"] != 32):
        raise ValueError("Unmatched protocols")
    _,_,matched,trained,face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    bank = gate.prior.history(nominal,trained,matched,face,docs,cable)
    append = gate.prior.rack.ferrule.append_history
    bank = append(bank,[dict(goal_m=t["goal_m"],tool_m=cable["tool_m"]) for t in drawer["trials"]])
    bank = append(bank,[dict(goal_m=g,tool_m=cable["tool_m"]) for g in rail["goals_m"]])
    if io.digest(bank) != clip["historical_bank_sha256"]:
        raise ValueError("Unmatched clip-tower exclusions")
    axial,diag = [io.pinned(ref)["model"] for ref in (source.base.ADAPTER,prior.dev.replay.ADAPTER)]
    train = trained["train_rows"]+axial["body"]["synthetic_equivalents"]+diag["body"]["added"]+cable["training_rows"]+clip["training"]+calibrated["training"]
    goals = p["goals_m"]
    spacing = gate.prior.rack.separation(goals,bank,train)
    bc,geo = sim.source.radial.bc,sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(aspect["section_mm"]))
    if geo.properties(arm) != aspect["properties"]:
        raise ValueError("Different forearm geometry")
    state = aspect["release"]
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    rows, executions = [], []
    def add(family,idx,section,mark,allowed):
        rows.append(dict(family=family,index=idx,section=section,goal_m=mark["goal_m"],status=mark["request_status"],
                         passed=mark["passed"],allowed=allowed,trace_sha256=mark["trace_sha256"],metrics=mark["metrics"]))
    for s in sections:
        for i,m in enumerate(calibrated["trials"][s]):
            add("guide_rail",i,s,m,m["predictions"][s])
    for i,goal in enumerate(goals):
        old = clip["trials"][i]
        if goal != old["goal_m"]:
            raise ValueError("Changed goal order")
        m = prior.parent.cal.study.mark(goal,old["request_status"],old["forecast"],old["ungated_run"],nominal)
        add("clip_tower",i,sections[0],m,old["corrected"]["allow"] if old["corrected"] else None)
        decision = ik = forecast = run = corrected = None
        gap = min(math.dist(np.subtract(goal,tool),r["delta_m"]) for r in train)
        status = "eligible" if all(r["eligible"] for r in spacing) and gap >= prior.dev.replay.policy.SPACING else "excluded"
        try:
            sim.axis.edge.reject_overlap(goal,tool,bank)
        except ValueError:
            status = "excluded"
        if status == "eligible":
            decision = prior.parent.query(docs,trained,axial,diag,cable["model"],tool,goal)
            status = decision["status"]
            if decision["command_m"] is not None:
                ik = bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                    end = ik["retarget_q_rad"]
                    forecast = gate.predict(arm,state,end,aspect,32)
                    corrected = prior.parent.cal.adjusted(forecast,calibrated["models"][sections[1]])
                    run = gate.dynamics.movement(arm,stock,state,end,goal,32,aspect["identity"]["inertia_kg_m2"],prep)
                else:
                    status = "ik_failed"
        m = prior.parent.cal.study.mark(goal,status,forecast,run,aspect)
        add("clip_tower",i,sections[1],m,corrected["allow"] if corrected else None)
        executions.append(dict(goal_m=goal,delta_gap_m=gap,decision=decision,ik=ik,forecast=forecast,corrected=corrected,run=run))
    for s in sections:
        for i,r in enumerate(r for r in bore["trials"] if r["section"] == s):
            m = r["assessment"]
            add("offset_bore",i,s,m,m["predictions"][s])
    contexts = {"rail_only":[("guide_rail",i) for i in range(2)],
                "first_mark_each_non_bore":[(f,0) for f in FAMILIES[:2]],
                "all_non_bore":[(f,i) for f in FAMILIES[:2] for i in range(2)],
                "all_marks":[(f,i) for f in FAMILIES for i in range(2)]}
    return dict(schema="daedalus.coverage_section_choice.v1", sources=dict([prior.parent.CALIBRATION,prior.parent.aspect.PRIOR,
                prior.parent.aspect.RAIL,lessons.EVALUATION,source.NOMINAL,prior.dev.ASPECT,source.parent.PREP,gate.prior.CABLE,
                gate.DRAWER,source.base.ADAPTER,prior.dev.replay.ADAPTER]),designs=ids,protocol=p,spacing=spacing,
                native_models={s:m["sha256"] for s,m in calibrated["models"].items()},rows=rows,candidate_clip=executions,
                decisions={k:select(rows,ids,v) for k,v in contexts.items()},
                scope="Retrospective minimum-mass choice for explicit mark requirements. Same frozen Cartesian policy, native section demand corrections, independent 32-tick marks. Abstention leaves physical outcome unknown.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
