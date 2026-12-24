"""One fixed 0.5 s terminal hold, followed by gated arch execution from achieved state."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_commissioning_dynamics as prep

SHA = "1ecf80d5b7a9a1b46adbb4624447699d0af74cb783db78922d918086fb0bad5c"
ARCHIVE = prep.ARCHIVE.with_name("embodiment-arch-settled-handoff-v1.json")
prior = prep.task.prior
physics = prior.physics
N = 16


def phase(arm, measure, state, end, goal, limits, start_tick):
    knots = [state["reference_q_rad"],end] if end is not None else [state["reference_q_rad"]]
    refs = [dict(time_s=i/32,reference_q_rad=physics.loaded.reference(knots,[N],i)[0].tolist()) for i in range(N+1)]
    sim,beam = physics.loaded.phase(arm,np.array(state["q_rad"]),np.array(state["qd_rad_s"]),knots,[N],goal,refs,limits)
    trace = sim["trace"]
    stock = [measure(r) for r in trace]
    failures = [dict(tick=start_tick+s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    checks = dict(**beam["checks"],completed=sim["completed"] and trace[-1]["tick"]==N,
                  unclipped=sim["clipped_commands"]==0,stock=not failures and all(len(s["pairs"])==10 for s in stock))
    if any(state[k]!=trace[0][k] for k in ("q_rad","qd_rad_s","reference_q_rad")):
        raise ValueError("Phase boundary changed")
    return dict(start_tick=start_tick,deadline_s=(start_tick+N)/32,start=trace[0],terminal=trace[-1],
                metrics=physics.parent.metrics(sim,beam),checks=checks,failed_pairs=failures,
                min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),
                trace_sha256=prior.source.bc._digest(trace),stock_sha256=prior.source.bc._digest(stock),
                references_sha256=prior.source.bc._digest(refs))


def sequence(arm, measure, model, goals, state, active, limits):
    rows = []
    for i,goal in enumerate(goals):
        start_tick = 80+i*N
        row = dict(site=i+1,goal_m=goal,deadline_s=(start_tick+N)/32,status="blocked",request=None,decision=None,ik=None,run=None)
        rows.append(row)
        if not active:
            continue
        active=False
        q=state["q_rad"]
        tool=forward_kinematics(arm,q).tool_position().tolist()
        d=prior.dispatch("adapted",model,tool,goal)
        row.update(request=dict(tool_xyz=tool,goal_xyz=goal,model_sha256=prior.source.bc._digest(model)),decision=d)
        if d["command_m"] is None:
            row["status"]="abstained"
            continue
        ik=prior.source.bc.solve_position(arm,d["command_m"],q,.0001,[4.]*6,70,2700.)
        row["ik"]=ik
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            row["status"]="ik_failed"
            continue
        run=phase(arm,measure,state,ik["retarget_q_rad"],goal,limits,start_tick)
        active=all(v is True for v in run["checks"].values())
        row.update(run=run,status="passed" if active else "failed")
        state=run["terminal"]
    return rows


def audit():
    pin=prior.source.pinned
    src=pin(prep.ARCHIVE,SHA)
    model=pin(prior.source.ARCHIVE,prior.SHA)["model"]
    if (src["adapted_sha256"]!=prior.source.bc._digest(model) or src["limits"]!=prior.LIMITS or
        (src["kp"],src["kd"],src["payload_kg"],src["plant_hz"],src["control_hz"])!=(36,12,.125,256,32)):
        raise ValueError("Unexpected policy or simulator")
    cases={}
    for name,delta in (("short",-.02),("nominal",0.)):
        c=src["cases"][name]
        base,=[r for r in c["runs"] if r["ticks"]==64]
        original=prep.task.wall.parent.bc._changed_forearm_length(prep.task.wall.parent.bc.build_arm(),delta)
        arm=prep.task.wall.section_arm(original,(40,80,3.5))
        if (prep.task.wall.properties(arm)["design_sha256"]!=c["design_sha256"] or base["handoff_eligible"] or
            not all(base["checks"][k] for k in ("deadline","unclipped","travel","stock","stress_pa","displacement_m"))):
            raise ValueError("Unexpected accepted, stopped or physically rejected preparation")
        measure=physics.schedule.stock_evaluator(arm)
        hold=phase(arm,measure,base["terminal"],None,c["target_tcp_m"],src["limits"],64)
        last=hold["terminal"]
        error=float(np.max(np.abs(np.subtract(last["q_rad"],c["target_q_rad"]))))
        speed=float(np.max(np.abs(last["qd_rad_s"])))
        hold["checks"].update(terminal_joint=error<=src["joint_endpoint_limit_rad"],
                              terminal_speed=speed<=src["terminal_speed_limit_rad_s"])
        active=all(v is True for v in hold["checks"].values())
        rows=sequence(arm,measure,model,src["task"]["xyz_m"][1:],last,active,src["limits"])
        cases[name]=dict(design_sha256=c["design_sha256"],original_checks=base["checks"],hold=hold,
            terminal_joint_error_rad=error,terminal_speed_rad_s=speed,released=active,
            sites=rows,sequence_pass=all(s["status"]=="passed" for s in rows))
    return dict(schema="daedalus.arch_settled_handoff.v1",sources={prep.ARCHIVE.name:SHA,prior.source.ARCHIVE.name:prior.SHA},
                cases=cases,**{k:src[k] for k in ("task","limits","adapted_sha256","joint_endpoint_limit_rad",
                "terminal_speed_limit_rad_s","control_hz","plant_hz","kp","kd","payload_kg")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
