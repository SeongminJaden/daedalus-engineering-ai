"""Three predeclared deadlines for the selected 150 g indicator-plate arm."""
import math
import numpy as np
from . import embodiment_spacer_disjoint_payload as loaded
from . import embodiment_indicator_payload_choice as choice

io,sim,source,parent=choice.io,choice.sim,choice.source,choice.parent
PARENT=("embodiment-indicator-payload-choice-v1.json","8a7e3c02eed9fbe44443b3586ff9887556b2d068aa2f39b23ed8eb860a8c22bf")
TICKS=(32,48,64)


def forecast(arm,state,target,identity,caps,limits,mass,ticks):
    if ticks not in TICKS or not math.isfinite(mass) or mass<0:
        raise ValueError("Unsupported duration or payload")
    rotor=parent.gate.prior.rotor
    beam=rotor.loaded.replay.SCHEDULE.parent.beam.beam
    props=beam.section(arm)
    shoulder,=[i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    elbow,=[i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm"]
    samples=[]
    for i in range(ticks+1):
        q,v,a=rotor.loaded.reference([state["reference_q_rad"],target],[ticks],i)
        rigid=rotor.loaded.payload.torque(arm,q,v,a,mass)
        tau=rotor.controller.compensate(rigid,a,shoulder,identity["inertia_kg_m2"])
        b=beam.response(arm,props,(q,v,a),mass,rigid,elbow)
        sample=dict(time_s=i/32,torque_nm=float(np.max(np.abs(tau))),stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"])
        if not all(math.isfinite(x) for x in sample.values()):
            raise ValueError("Nonfinite forecast")
        samples.append(sample)
    thresholds=dict(torque_nm=caps["requested_torque_nm"],stress_pa=caps["stress_pa"],displacement_m=limits["displacement_limit_m"])
    governing={k:max(range(ticks+1),key=lambda i:samples[i][k]) for k in thresholds}
    margins={k:c-samples[governing[k]][k] for k,c in thresholds.items()}
    return dict(samples=samples,governing=governing,margins=margins,allow=all(x>=0 for x in margins.values()))


def shortest(roster):
    if [r["ticks"] for r in roster]!=list(TICKS):
        raise ValueError("Incomplete or reordered schedule roster")
    return next((r["ticks"] for r in roster if r["forecast"]["allow"] is True),None)


def audit():
    previous,control,seq,donor,prep,model=map(io.pinned,(PARENT,choice.CONTROL,choice.indicator.station.SEQUENCE,
                                            source.NOMINAL,source.parent.PREP,choice.indicator.MODEL))
    if choice.choose(control)!=previous["decision"] or previous["payload_kg"]!=choice.PAYLOAD_KG:
        raise ValueError("Changed development choice or load")
    row,=[r for r in previous["rows"] if r["selected"]]
    section=row["section_mm"]
    index,=[i for i,r in enumerate(control["branches"]) if r["section_mm"]==section]
    branch=control["branches"][index]
    prefix=seq["branches"][index]
    state=choice.indicator.station.sequence.handoff(prefix["second"]["run"],prefix["second"]["assessment"])
    p=control["protocol"]
    ident=p["identities"][index]
    arm=sim.source.transfer.wall.section_arm(sim.source.radial.bc._changed_forearm_length(sim.source.radial.bc.build_arm(),-.02),tuple(section))
    action=choice.indicator.previous.infer(model["model"],branch["modes"]["baseline"]["action"],branch["tool_m"],p["goal_m"])
    if (io.digest(state)!=row["handoff_sha256"] or sim.source.transfer.wall.properties(arm)["design_sha256"]!=ident["arm_sha256"]
            or prefix["identity"]!=ident or action!=row["action"] or prep["limits"]!=p["limits"] or p["rates_hz"]!=[32,256]):
        raise ValueError("Changed plant, request or physical gates")
    execution=control["executions"][branch["modes"]["adapted"]["execution_key"]]
    end=execution["ik"]["retarget_q_rad"]
    mass=previous["payload_kg"]
    roster=[]
    for ticks in TICKS:
        prediction=forecast(arm,state,end,ident,p["caps"],p["limits"],mass,ticks)
        if ticks==32 and prediction!=row["forecast"]:
            raise ValueError("Forecast does not reproduce 32-tick control")
        roster.append(dict(ticks=ticks,seconds=ticks/32,forecast=prediction))
    selected=shortest(roster)
    receipt=dict(sources=dict([PARENT,choice.CONTROL,choice.indicator.station.SEQUENCE,source.NOMINAL,source.parent.PREP,choice.indicator.MODEL]),
                 parent_choice_sha256=previous["decision"]["sha256"],identity=ident,section_mm=section,goal_m=p["goal_m"],
                 model_sha256=model["model"]["sha256"],action=action,release_sha256=io.digest(state),end_q_rad=end,payload_kg=mass,
                 rates_hz=p["rates_hz"],caps=p["caps"],limits=p["limits"],roster=roster,selected_ticks=selected)
    seal=io.digest(receipt)
    run=assessment=None
    if selected is not None:
        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run=loaded.movement(arm,arm,stock,state,end,p["goal_m"],selected,ident["inertia_kg_m2"],prep,mass=mass)
        assessment=parent.replay.guide.mark(p["goal_m"],"issued",roster[TICKS.index(selected)]["forecast"],run,
                                           dict(donor,identity=ident,release=state))
    return dict(schema="daedalus.indicator_load_retiming.v1",receipt=receipt,receipt_sha256=seal,run=run,assessment=assessment,
                scope="Synthetic 150 g known load step on the unchanged 125 g rail terminal state. Uniform per-tick forecast before replay; "
                      "single shortest eligible schedule, no fallback after outcome. Commissioning under 150 g unassessed.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
