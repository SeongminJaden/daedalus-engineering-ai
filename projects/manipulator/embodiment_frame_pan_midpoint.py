"""One fixed Cartesian midpoint followed by the registered pan; no learned waypoint placement."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_pan_release_transfer as prior

DIRECT=("embodiment-frame-pan-release-transfer-v1.json","9d6e49940efe11c7756c8cf6e56402a6ba72d8278f29a15306f518353f700c7f")
seq,pan,io=prior.seq,prior.pan,prior.io


def goals(tool,goal):
    return [((np.asarray(tool)+goal)/2).tolist(),list(goal)]


def attempt(goal,state,gate,query,measure):
    row=dict(goal_m=goal,admission=gate,start_sha256=io.digest(state) if state is not None else None,
             commands=None,physical=None,status="blocked_predecessor" if state is None else "excluded")
    if state is None or not gate["admitted"]:
        return row,None
    row["commands"]=query()
    command=row["commands"]["adapted"]
    if command is None:
        row["status"]="abstained"
        return row,None
    witness,end=measure(command)
    row.update(status=witness["status"],physical=witness)
    return row,end


def report():
    refs=(DIRECT,prior.selector.PAN,pan.prior.ADAPTED,pan.prior.curriculum.audit.CARTON,pan.prior.curriculum.audit.MODEL,
          seq.prior.static.FIXTURE,seq.prior.replay.source.NOMINAL,seq.prior.replay.source.parent.PREP)
    direct,old,adapted,carton,frozen,record,donor,prep=map(io.pinned,refs)
    protocol=direct["registration"]
    if (io.digest(protocol)!=direct["registration_sha256"] or protocol["caps"]!=donor["caps"]
            or direct["run"] is not None or any(v["status"]!="abstained" for v in direct["decisions"].values())
            or protocol["checkpoint"]!=adapted["model"]["sha256"] or protocol["baseline"]!=frozen["model"]["sha256"]
            or prep["limits"]!=donor["limits"] or protocol["payload_kg"]!=seq.selection.timing.loaded.MASS):
        raise ValueError("Unmatched direct control")
    state=seq.prior.replay.check_release(record,donor)
    src=seq.prior.static.dowel
    geo,bc=src.sim.source.transfer.wall,src.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    def tcp(s):
        return forward_kinematics(arm,s["q_rad"]).tool_position().tolist()
    if io.digest(state)!=protocol["start_sha256"] or props!=donor["properties"] or tcp(state)!=direct["tool_m"]:
        raise ValueError("Changed commissioned release")
    hist,train=pan.banks(arm,carton,adapted["training_rows"])
    if io.digest(hist)!=protocol["history_sha256"] or io.digest(train)!=protocol["training_sha256"]:
        raise ValueError("Changed exclusion banks")
    goal=protocol["goal_m"]
    marks=goals(tcp(state),goal)
    bank=[hist[0],list(hist[1])+[tuple(np.subtract(goal,s)) for s in (direct["tool_m"],old["tool_m"])]]
    reg=dict(sources=dict(refs),start_sha256=io.digest(state),goals_m=marks,policy=protocol["checkpoint"],
             baseline=protocol["baseline"],design=donor["identity"],ticks=[32,32],rates_hz=[32,256],
             payload_kg=protocol["payload_kg"],caps=protocol["caps"],limits=prep["limits"],
             rule="single arithmetic midpoint of initial achieved TCP and fixed registered pan; no replacements",
             history_sha256=io.digest(bank),training_sha256=io.digest(train))
    seal=io.digest(reg)
    adapter=pan.prior.curriculum.adapter
    frame=frozen["evaluation_frame"]
    rot,offset=adapter.frame(frame)
    def local(p):
        return 1000*(rot.T@(np.asarray(p)-offset))
    stock=src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    legs=[]
    for index,mark in enumerate(marks):
        gate=tool=None
        if state is not None:
            tool=tcp(state)
            # Pan itself is intentionally reused at leg 2. Its two prior request vectors
            # remain excluded in both legs. The novel midpoint must also clear the pan.
            history=[bank[0]+[tuple(goal)] if index==0 else bank[0],bank[1]]
            gate=pan.fixture.prior.s.admission(mark,tool,history,train)
            gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=.020
        def query():
            return {k:adapter.predict(m,local(tool),local(mark),frame)["radial"]
                    for k,m in (("adapted",adapted["model"]),("frozen",frozen["model"]))}
        def measure(command):
            ik=bc.solve_position(arm,command,state["q_rad"],.0001,[4.]*6,70,2700.)
            w=dict(ik=ik,static=None,run=None,checks=None,status="ik_failed")
            if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
                return w,None
            ep=src.endpoint(arm,props,stock,ik["retarget_q_rad"],mark,donor["identity"]["mass_kg"],donor)
            w.update(static=ep,status="static_fail")
            if not ep["eligible"]:
                return w,None
            run=seq.selection.timing.movement(arm,stock,state,ep["q_rad"],mark,32,donor["identity"]["inertia_kg_m2"],prep)
            trace=run["trace"]
            if io.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items()):
                raise ValueError("Discontinuous trace")
            checks={k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
            checks.update(mass=ep["checks"]["mass"],torque_budget=run["peak_requested_nm"]<=reg["caps"]["requested_torque_nm"],
                          stress_budget=run["stress_pa"]<=reg["caps"]["stress_pa"])
            if set(checks)!=prior.selector.GATES:
                raise ValueError("Different gate roster")
            passed=all(checks.values())
            w.update(status="passed" if passed else "failed",run=run,checks=checks)
            return w,{k:trace[-1][k] for k in state} if passed else None
        row,state=attempt(mark,state,gate,query,measure)
        legs.append(row)
        if tool is not None:
            bank=[list(bank[0])+[tuple(mark)],list(bank[1])+[tuple(np.subtract(mark,tool))]]
    return dict(schema="daedalus.frame_pan_midpoint.v1",registration=reg,registration_sha256=seal,
                ideal_half_length_m=math.dist(direct["tool_m"],goal)/2,legs=legs,completed=state is not None,
                scope="Exploratory on reused pan, doubled maximum task duration. Deterministic waypoint, sealed "
                      "policies, no fitting. Frozen queries conditional on adapted achieved states. No hardware or contact.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
