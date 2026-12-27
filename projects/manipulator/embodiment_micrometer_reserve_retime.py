"""One fixed 80-tick continuation for the previously selected 3.61 mm plant."""
import math
import numpy as np
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_micrometer_strip_transfer as strip
from . import embodiment_precedence_continuation_transfer as selection

SOURCE=("embodiment-precedence-continuation-transfer-v1.json","bed84b969068275996e049e8a68127ae90abfb5eef994342d5736172523e5495")
TICKS=80


def forecast(arm,state,end,ident,p,ticks):
    if ticks not in (64,TICKS):
        raise ValueError("Unregistered clock")
    rotor=cap.timing.parent.gate.prior.rotor
    beam=rotor.loaded.replay.SCHEDULE.parent.beam.beam
    props=beam.section(arm)
    shoulder,=(i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder")
    elbow,=(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    rows=[]
    for i in range(ticks+1):
        q,v,a=rotor.loaded.reference([state["reference_q_rad"],end],[ticks],i)
        rigid=rotor.loaded.payload.torque(arm,q,v,a,p["payload_kg"])
        tau=rotor.controller.compensate(rigid,a,shoulder,ident["inertia_kg_m2"])
        b=beam.response(arm,props,(q,v,a),p["payload_kg"],rigid,elbow)
        rows.append(dict(time_s=i/32,torque_nm=float(np.max(np.abs(tau))),stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
    bounds=dict(torque_nm=p["caps"]["requested_torque_nm"],stress_pa=p["caps"]["stress_pa"],displacement_m=p["limits"]["displacement_limit_m"])
    governing={k:max(range(ticks+1),key=lambda i:rows[i][k]) for k in bounds}
    margins={k:c-rows[governing[k]][k] for k,c in bounds.items()}
    if not all(math.isfinite(v) for row in rows for v in row.values()):
        raise ValueError("Invalid forecast")
    return dict(samples=rows,governing=governing,margins=margins,allow=all(v>=0 for v in margins.values()))


def audit():
    study=strip.io.pinned(SOURCE)["contexts"]["joint_reserve"]
    doc=strip.io.pinned(selection.NEXT)
    p=doc["protocol"]
    plan=study["receipt"]["body"]["plan"]
    if (plan["wall_mm"]!="3.61" or study["continuation"]["status"]!="failed_reserve" or
            strip.io.digest(p)!=doc["protocol_sha256"] or p["payload_kg"]!=.15 or p["ticks"]!=64):
        raise ValueError("Different development witness")
    row,=(r for r in doc["rows"] if r["start"]["identity"]["arm_sha256"]==plan["arm"])
    ident=row["start"]["identity"]
    method=row["methods"]["isotropic"]
    witness=row["executions"][method["execution"]]
    old=witness["run"]
    state={k:old["trace"][0][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    if (strip.io.digest(state)!=row["start"]["release_sha256"] or
            strip.io.digest(old["trace"])!=study["continuation"]["trace"] or plan["model"]!=p["models"][1]):
        raise ValueError("Different command or achieved handoff")
    bc,wall=cap.sim.source.radial.bc,cap.sim.source.transfer.wall
    arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.61))
    if wall.properties(arm)["design_sha256"]!=plan["arm"]:
        raise ValueError("Different plant")
    end=witness["ik"]["retarget_q_rad"]
    if forecast(arm,state,end,ident,p,64)!=witness["forecast"]:
        raise ValueError("64-tick forecast did not reproduce")
    pred=forecast(arm,state,end,ident,p,TICKS)
    run=assessment=None
    if pred["allow"]:
        *_,donor,prep=strip.relay.socket.previous.registry()
        stock=cap.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run=cap.loaded.movement(arm,arm,stock,state,end,p["selected_goal_m"],TICKS,ident["inertia_kg_m2"],prep,mass=.15)
        assessment=cap.parent.replay.guide.mark(p["selected_goal_m"],method["status"],pred,run,dict(donor,identity=ident,release=state))
        if run["trace"][0]["command"]!=old["trace"][0]["command"]:
            raise ValueError("Different initial motor command")
    limits=study["receipt"]["body"]["selection"]
    passed=None if run is None else (assessment["passed"] and all(run["checks"].values()) and
        run["stress_pa"]<=limits["stress_cap_pa"] and run["peak_requested_nm"]<=limits["torque_cap_nm"])
    return dict(schema="daedalus.micrometer_reserve_retime.v1",sources=dict((SOURCE,selection.NEXT)),start=row["start"],model=plan["model"],
                action=method["action"],end_q_rad=end,payload_kg=.15,goal_m=p["selected_goal_m"],old=study["continuation"],
                old_ticks=64,new_ticks=TICKS,prefix_s=4,forecast=pred,assessment=assessment,run=run,reserve_pass=passed,
                old_deadline_error_m=run["trace"][64]["error_m"] if run and len(run["trace"])>64 else None,
                caps=dict(torque_nm=limits["torque_cap_nm"],stress_pa=limits["stress_cap_pa"]),
                scope="One exploratory retime on a reused continuation. Pinned achieved predecessor, policy action and IK; "
                "unchanged native forecast and physical gates. Revised full clock 6.5 s, hardware unassessed.")


if __name__=="__main__":
    print(strip.io.io.prior.encoded(audit()),end="")
