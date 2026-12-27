"""Execute the sealed 24-tick choice with true feedback on both ordered dowel marks."""
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_timing_transfer as selection

prior=selection.source.prior
io,sim=prior.io,prior.sim
CHOICE=("embodiment-frame-timing-transfer-v1.json","96799018765d16b4be631b941ae66afddea8cdd05170e951195190f0da5cc563")
FIELDS=("q_rad","qd_rad_s","reference_q_rad")


def handoff(run,state,identity,caps):
    if (io.digest(run["trace"])!=run["trace_sha256"] or any(run["trace"][0][k]!=v for k,v in state.items())
            or set(run["checks"])-{"terminal_joint","terminal_speed"}!=prior.replay.source.base.GATES):
        raise ValueError("Invalid state continuity, clock evidence or gates")
    checks={k:v for k,v in run["checks"].items() if k not in ("terminal_joint","terminal_speed")}
    checks.update(mass=identity["mass_kg"]<=caps["mass_kg"],torque_budget=run["peak_requested_nm"]<=caps["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=caps["stress_pa"])
    if all(v is True for v in checks.values()):
        if run["trace"][-1]["tick"]!=24:
            raise ValueError("Incomplete motion declared passing")
        return checks,{k:run["trace"][-1][k] for k in FIELDS}
    return checks,None


def audit():
    pick,base,fixture,modeldoc,screen,historical,donor,prep=map(io.pinned,(CHOICE,selection.source.SEQUENCE,
        prior.static.FIXTURE,prior.static.MODEL,prior.SCREEN,prior.CONTROL,prior.replay.source.NOMINAL,prior.replay.source.parent.PREP))
    rows=[dict(r,candidates={int(k):v for k,v in r["candidates"].items()}) for r in pick["development"]]
    receipt=selection.decision(rows)
    if receipt!=pick["decision"] or receipt["body"]["selected"]!=24 or pick["sources"].get(selection.source.SEQUENCE[0])!=selection.source.SEQUENCE[1]:
        raise ValueError("Different selected schedule or source")
    model=modeldoc["model"]
    initial=prior.replay.check_release(fixture,donor)
    if (initial!=base["initial_release"] or base["design"]!=pick["design"] or donor["identity"]!=base["design"]
            or donor["caps"]!=pick["caps"] or donor["limits"]!=prep["limits"] or model["sha256"]!=base["models_sha256"]
            or model["sha256"]!=pick["model"] or base["payload_kg"]!=selection.timing.loaded.MASS or base["rates_hz"]!=[32,256]):
        raise ValueError("Changed model, plant or limits")
    _,_,matched,trained,face=sim.focus.gasket.sealed_inputs()
    docs={k:io.pinned((k,v)) for k,v in face["sources"].items()}
    src=prior.replay.source
    bank=src.parent.prior.exclusion_bank(docs,matched,trained,face,io.pinned(src.base.adapter.EVALUATION))
    extensions=sim.axis.edge.exclusions([dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for l in donor["legs"]])
    bank=[sorted(set(a).union(b)) for a,b in zip(bank,extensions,strict=True)]
    if io.digest(bank)!=historical["protocol"]["history_sha256"]:
        raise ValueError("Changed registration bank")
    lessons,_=prior.static.adapter.load(prior.static.adapter.fmt.ROOT,prior.static.adapter.TRAIN,"source_teacher_sha256")
    train=trained["train_rows"]+io.pinned(src.base.ADAPTER)["model"]["body"]["synthetic_equivalents"]+lessons
    bc,wall=sim.source.radial.bc,sim.source.transfer.wall
    arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    if wall.properties(arm)!=donor["properties"]:
        raise ValueError("Different arm assembly")
    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    fs=screen["frame"]
    rot,off=prior.static.adapter.frame(fs)
    states={label:initial for label in ("hull","radial")}
    legs=[]
    for mark,goal in enumerate(fixture["goals_m"]):
        runs,decisions={},{}
        for label,s in list(states.items()):
            states[label]=None
            key=cmd=admission=None
            status="blocked_predecessor"
            if s is not None:
                tool=forward_kinematics(arm,s["q_rad"]).tool_position().tolist()
                admission=selection.source.admission(goal,tool,bank,train)
                status="excluded" if not admission["admitted"] else "abstained"
                if admission["admitted"]:
                    cmd=prior.static.adapter.predict(model,1000*(rot.T@(np.asarray(tool)-off)),1000*(rot.T@(np.asarray(goal)-off)),fs)[label]
                if cmd is not None:
                    key=io.digest([s,goal,cmd])
                    if key not in runs:
                        ik=bc.solve_position(arm,cmd,s["q_rad"],.0001,[4.]*6,70,2700.)
                        run=checks=end=None
                        if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                            run=selection.timing.movement(arm,stock,s,ik["retarget_q_rad"],goal,24,donor["identity"]["inertia_kg_m2"],prep)
                            checks,end=handoff(run,s,donor["identity"],donor["caps"])
                            if mark==0 and run["trace_sha256"]!=rows[0]["candidates"][24]["trace_sha256"]:
                                raise ValueError("First leg does not reproduce matched-start control")
                        runs[key]=dict(start=s,command_m=cmd,ik=ik,run=run,checks=checks,end=end)
                    states[label]=runs[key]["end"]
                    status="passed" if states[label] is not None else "failed" if runs[key]["run"] else "ik_failed"
            decisions[label]=dict(status=status,command_m=cmd,execution=key,admission=admission)
        legs.append(dict(goal_m=goal,decisions=decisions,runs=runs,matched_start_sha256=rows[mark]["state_sha256"],
                         matched_control=rows[mark]["candidates"][24]))
    return dict(schema="daedalus.frame_selected_sequence.v1",sources=dict((CHOICE,selection.source.SEQUENCE,prior.static.FIXTURE,
                prior.static.MODEL,prior.SCREEN,prior.CONTROL,src.NOMINAL,src.parent.PREP)),selection=receipt,initial=initial,
                design=donor["identity"],model=model["sha256"],ticks=[24,24],rates_hz=[32,256],payload_kg=base["payload_kg"],caps=donor["caps"],
                legs=legs,completed={k:v is not None for k,v in states.items()},
                scope="Reused dowel development route. Actual q, velocity and reference carried; both policies requery achieved FK. "
                "Matched-start suffix is a diagnostic reference only. No ceramic trial, new design selection or hardware test.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
