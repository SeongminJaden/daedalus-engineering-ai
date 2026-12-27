"""A single 72-tick probe between the observed two micrometer deadlines."""
import math
import numpy as np
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_micrometer_reserve_retime as prior

SOURCE=("embodiment-micrometer-reserve-retime-v1.json","654f30d8d8881a3de7c82dfcce40f6930c794507ffaebbcea1a9d34cf58ae258")
TICKS=72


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
    io=prior.strip.io
    base=io.pinned(SOURCE)
    doc=io.pinned(prior.selection.NEXT)
    p=doc["protocol"]
    if (base["sources"].get(prior.selection.NEXT[0])!=prior.selection.NEXT[1]
            or io.digest(p)!=doc["protocol_sha256"] or p["rates_hz"]!=[32,256] or base["new_ticks"]!=80
            or base["model"]!=p["models"][1] or p["payload_kg"]!=base["payload_kg"]
            or base["goal_m"]!=p["selected_goal_m"] or base["caps"]!={"torque_nm":3.58,"stress_pa":91500.}):
        raise ValueError("Changed continuation protocol")
    row,=(r for r in doc["rows"] if r["start"]==base["start"])
    ident=row["start"]["identity"]
    method=row["methods"]["isotropic"]
    witness=row["executions"][method["execution"]]
    old=witness["run"]
    long=base["run"]
    first=old["trace"][0]
    state={k:first[k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    end=base["end_q_rad"]
    if (io.digest(state)!=base["start"]["release_sha256"] or long["trace"][0]!=first
            or io.digest(long["trace"])!=long["trace_sha256"] or io.digest(old["trace"])!=base["old"]["trace"]
            or base["action"]!=method["action"] or end!=witness["ik"]["retarget_q_rad"]):
        raise ValueError("Different controls, release or action")
    bc,wall=cap.sim.source.radial.bc,cap.sim.source.transfer.wall
    arm=wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.61))
    if wall.properties(arm)["design_sha256"]!=ident["arm_sha256"] or forecast(arm,state,end,ident,p,64)!=witness["forecast"]:
        raise ValueError("Different design or forecast")
    pred=forecast(arm,state,end,ident,p,TICKS)
    run=assessment=passed=None
    if pred["allow"]:
        *_,donor,prep=prior.strip.relay.socket.previous.registry()
        stock=cap.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run=cap.loaded.movement(arm,arm,stock,state,end,base["goal_m"],TICKS,ident["inertia_kg_m2"],prep,mass=p["payload_kg"])
        assessment=cap.parent.replay.guide.mark(base["goal_m"],method["status"],pred,run,dict(donor,identity=ident,release=state))
        if run["trace"][0]!=first:
            raise ValueError("Initial state or actuation changed")
        passed=assessment["passed"] and all(run["checks"].values()) and run["stress_pa"]<=91500 and run["peak_requested_nm"]<=3.58
    passing=[ticks for ticks,ok in ((64,base["old"]["status"]=="passed"),(72,passed),(80,base["reserve_pass"])) if ok is True]
    return dict(schema="daedalus.micrometer_intermediate_clock.v1",sources=dict((SOURCE,prior.selection.NEXT)),start=base["start"],
                goal_m=base["goal_m"],action=base["action"],model=base["model"],end_q_rad=end,payload_kg=p["payload_kg"],
                prefix_s=4,ticks=TICKS,route_deadline_s=6.25,caps=base["caps"],forecast=pred,assessment=assessment,
                run=run,reserve_pass=passed,earliest_observed_passing_ticks=min(passing,default=None),
                error_at_6s_m=run["trace"][64]["error_m"] if run and len(run["trace"])>64 else None,
                controls=[dict(ticks=t,peak_requested_nm=r["peak_requested_nm"],trace_sha256=r["trace_sha256"])
                          for t,r in ((64,old),(80,long))],
                scope="Reused synthetic micrometer task, two fixed prefix motions, single schedule intervention. "
                "Earliest passing applies only to 64/72/80 observed ticks. No hardware qualification.")


if __name__=="__main__":
    print(prior.strip.io.io.prior.encoded(audit()),end="")
