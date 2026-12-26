"""Seal a section choice on indicator-plate evidence before a known payload step."""
import math
from core.assembly import forward_kinematics
from . import embodiment_spacer_disjoint_payload as loaded
from . import embodiment_indicator_plate_transfer as indicator

io,sim,parent,source=indicator.io,indicator.sim,indicator.parent,indicator.source
CONTROL=("embodiment-indicator-plate-transfer-v1.json","95e1ed3bf9de4bf156b168f53e8587a56277e628b308a65e30a06e034e069af1")
PAYLOAD_KG=.150


def choose(control):
    p=control["protocol"]
    if io.digest(p)!=control["protocol_sha256"] or p["payload_kg"]!=.125:
        raise ValueError("Unexpected selection protocol")
    caps=dict(mass_kg=p["caps"]["mass_kg"],requested_nm=p["caps"]["requested_torque_nm"],stress_pa=p["caps"]["stress_pa"],
              displacement_m=p["limits"]["displacement_limit_m"],tracking_m=p["limits"]["goal_limit_m"])
    rows=[]
    for branch,identity in zip(control["branches"],p["identities"],strict=True):
        k=branch["modes"]["adapted"]["execution_key"]
        e=control["executions"].get(k)
        m=e["assessment"] if e else None
        metrics=m["metrics"] if m else None
        fractions=None
        if metrics is not None:
            if m["trace_sha256"]!=io.digest(e["run"]["trace"]):
                raise ValueError("Invalid physical evidence")
            values=dict(metrics,mass_kg=identity["mass_kg"])
            fractions={key:(cap-values[key])/cap for key,cap in caps.items()}
        eligible=bool(m and m["allowed"] is True and m["passed"] is True and fractions and
                      all(math.isfinite(v) and v>=0 for v in fractions.values()))
        rows.append(dict(section_mm=branch["section_mm"],mass_kg=identity["mass_kg"],fractional_margins=fractions,
                         eligible=eligible,score=min(fractions.values()) if eligible else None,source_execution=k))
    winner=min((r for r in rows if r["eligible"]),key=lambda r:(-r["score"],r["mass_kg"],r["section_mm"]),default=None)
    body=dict(source=list(CONTROL),target_m=p["goal_m"],selection_kg=.125,caps=caps,rows=rows,
              objective="largest minimum fractional reserve, then lower mass, then section dimensions",
              selected=winner["section_mm"] if winner else None)
    return dict(body=body,sha256=io.digest(body))


def audit():
    control=io.pinned(CONTROL)
    sealed=choose(control)
    p=control["protocol"]
    seq,ref,donor,prep=map(io.pinned,(indicator.station.SEQUENCE,indicator.MODEL,source.NOMINAL,source.parent.PREP))
    if (p["models"][1]!=ref["model"]["sha256"] or ref["model"]["body"]["parent_sha256"]!=p["models"][0]
            or p["limits"]!=prep["limits"] or p["rates_hz"]!=[32,256] or p["task"]["ticks"]!=32):
        raise ValueError("Changed command chain or control clock")
    results=[]
    for i,(branch,identity) in enumerate(zip(control["branches"],p["identities"],strict=True)):
        prefix=seq["branches"][i]
        state=indicator.station.sequence.handoff(prefix["second"]["run"],prefix["second"]["assessment"])
        if io.digest(state)!=branch["handoff_sha256"] or prefix["identity"]!=identity:
            raise ValueError("Mismatched load-step state")
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(branch["section_mm"]))
        tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if geo.properties(arm)["design_sha256"]!=identity["arm_sha256"] or tool!=branch["tool_m"]:
            raise ValueError("Changed arm or Cartesian observation")
        baseline=branch["modes"]["baseline"]["action"]
        mode=branch["modes"]["adapted"]
        action=indicator.previous.infer(ref["model"],baseline,tool,p["goal_m"])
        if action!=mode["action"]:
            raise ValueError("Changed frozen action")
        forecast=run=None
        status=action["status"]
        changed=dict(donor,identity=identity,payload_kg=PAYLOAD_KG,release=state)
        if action["command_m"] is not None:
            old=control["executions"][mode["execution_key"]]
            ik=old["ik"]
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                end=ik["retarget_q_rad"]
                if parent.gate.predict(arm,state,end,dict(changed,payload_kg=.125),32)!=old["forecast"]:
                    raise ValueError("Nominal forecast parity failed")
                forecast=parent.gate.predict(arm,state,end,changed,32)
                if forecast["allow"]:
                    stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                    run=loaded.movement(arm,arm,stock,state,end,p["goal_m"],32,identity["inertia_kg_m2"],prep,mass=PAYLOAD_KG)
                else:
                    status="forecast_withheld"
            else:
                status="ik_failed"
        mark=parent.replay.guide.mark(p["goal_m"],status,forecast,run,changed)
        results.append(dict(section_mm=branch["section_mm"],selected=branch["section_mm"]==sealed["body"]["selected"],
                            handoff_sha256=io.digest(state),action=action,forecast=forecast,run=run,assessment=mark))
    return dict(schema="daedalus.indicator_payload_choice.v1",decision=sealed,sources=dict([CONTROL,indicator.MODEL,
                indicator.station.SEQUENCE,source.NOMINAL,source.parent.PREP]),payload_kg=PAYLOAD_KG,rows=results,
                scope="Conditional known point-mass change at identical achieved 125 g handoff with no pickup impulse. "
                      "Controller, plant and equivalent-static beam use the new mass when simulation is permitted. "
                      "Withheld motion has no achieved outcome. No commissioning or approach at 150 g.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
