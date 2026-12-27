"""Sequential 95 mm datum to original lattice mark, with gated actual state handoff."""
import math
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_stratified_lattice_transfer as strata
from . import embodiment_stratified_design_choice as choice
from core.assembly import forward_kinematics

io,relay=strata.io,strata.relay
FIELDS=("q_rad","qd_rad_s","reference_q_rad")


def handoff(row,label,model,reg,initial):
    decision=row["policies"][label]
    evidence=choice.outcome(decision,row,model,reg["body"],reg["sha256"],initial)
    if evidence["passed"] is not True:
        return evidence,None
    run=row["executions"][decision["execution"]]["run"]
    caps=reg["body"]["caps"]
    if (run["stop"] is not None or not all(run["checks"].values()) or run["trace"][-1]["tick"]!=64
            or run["stress_pa"]>caps["stress_pa"] or run["peak_requested_nm"]>caps["requested_torque_nm"]
            or row["start"]["identity"]["mass_kg"]>caps["mass_kg"]):
        raise ValueError("Release conflicts with physical gates")
    return evidence,{k:run["trace"][-1][k] for k in FIELDS}


def audit():
    source,original,adapter=map(io.pinned,(choice.STRATA,strata.CONTROL,strata.lattice.ADAPTER))
    model=adapter["model"]
    starts,hist,train,_=strata.lattice.geometry_inputs()
    _,_,query,_,policy,donor,prep=relay.socket.previous.registry()
    src=source["cases"]["95"]
    reg=src["registration"]
    target=original["registration"]["body"]["selected_goal_m"]
    p=reg["body"]
    if (io.digest(p)!=reg["sha256"] or io.digest(original["registration"]["body"])!=original["registration"]["sha256"]
            or p["paired_registration_sha256"]!=io.digest(source["registration"]["body"])
            or p["selected_goal_m"]!=[.450,.195,.095] or target!=[.475,.220,.020]
            or model["sha256"]!=p["combined_model_sha256"] or io.digest(model["body"])!=model["sha256"]
            or any(p[k]!=original["registration"]["body"][k] for k in ("starts","rates_hz","ticks","caps","limits","payload_kg","model_sha256","combined_model_sha256"))
            or policy["model_sha256"]!=p["model_sha256"]):
        raise ValueError("Different first leg, second goal or policy")
    protocol=dict(sources=dict((choice.STRATA,strata.CONTROL,strata.lattice.ADAPTER)),goals_m=[p["selected_goal_m"],target],
                  model_sha256=p["model_sha256"],combined_model_sha256=model["sha256"],ticks=[64,64],
                  rates_hz=p["rates_hz"],payload_kg=p["payload_kg"],caps=p["caps"],limits=p["limits"],
                  first_leg_registration_sha256=reg["sha256"],history_sha256=io.digest(hist),training_sha256=io.digest(train))
    seal=io.digest(protocol)
    records=[]
    new_runs=0
    for arm,_,initial,ident in starts:
        start=dict(identity=ident,release_sha256=io.digest(initial))
        first,=[r for r in src["rows"] if r["start"]==start]
        cache={}
        branches={}
        for label,model_id in (("frozen",p["model_sha256"]),("combined",model["sha256"])):
            evidence,state=handoff(first,label,model_id,reg,initial)
            branch=dict(first=evidence,state=state,second_status="blocked_predecessor",action=None,execution=None,
                        second_physical_passed=None,route_passed=False)
            branches[label]=branch
            if state is None:
                continue
            tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            delta=[g-t for g,t in zip(target,tool,strict=True)]
            spacing=min(math.dist(delta,r["delta_m"]) for r in train)
            eligible=spacing>=.004
            try:
                relay.sim.axis.edge.reject_overlap(target,tool,hist)
            except ValueError:
                eligible=False
            branch.update(tool_m=tool,training_delta_gap_m=spacing,second_status="excluded")
            if not eligible:
                continue
            base=query(tool,target)
            act=base if label=="frozen" else cap.indicator.previous.infer(model,base,tool,target)
            if act is not base and act["command_m"] is not None:
                act=dict(act,branch="combined_lesson_linear")
            branch.update(action=act,second_status=act["status"])
            if act["command_m"] is None:
                continue
            start2=dict(identity=ident,release_sha256=io.digest(state))
            key=io.digest(dict(start=start2,command_m=act["command_m"],protocol_sha256=seal))
            if key not in cache:
                body=dict(p,starts=[start2],selected_goal_m=target,candidates=[dict(goal_m=target,eligible=True)],
                          sequence_sha256=seal,predecessor_trace_sha256=evidence["trace"])
                witness,=relay.socket.execute(dict(body=body,sha256=io.digest(body)),[(arm,tool,state,ident)],lambda *_:act,donor,prep)
                cache[key]=witness
                new_runs+=int(witness["run"] is not None)
            w=cache[key]
            branch.update(execution=key,second_status=w["status"],second_physical_passed=w["assessment"]["passed"],
                          route_passed=w["assessment"]["passed"] is True)
        records.append(dict(start=start,branches=branches,new_witnesses=cache))
    return dict(schema="daedalus.high_to_lattice.v1",protocol=protocol,protocol_sha256=seal,rows=records,
                new_plant_runs=new_runs,scope="Reused synthetic goals in a new order. Joint position, velocity and final "
                "reference pass across the 2 s boundary. Beam response is sampled algebraically from state, acceleration and "
                "applied torque; the model has no separate elastic state. A blocked route has no suffix physical verdict.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
