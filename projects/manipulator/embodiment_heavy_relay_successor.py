"""Fresh frozen-policy query and relay evaluation after the 3.66 mm return."""
import math
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_heavy_return_transfer as heavy

io,sim=cap.io,cap.sim
relay=heavy.control.prior
PARENT=("embodiment-heavy-return-transfer-v1.json","260d10753b37f3a2b61ce7b4850148b7fe909c3597d794376b71ccc4393ad782")


def authorized_state(doc):
    p,r=doc["protocol"],doc["run"]
    if io.digest(p)!=doc["protocol_sha256"] or r["trace_sha256"]!=io.digest(r["trace"]):
        raise ValueError("Changed predecessor")
    assessed=heavy.control.assess(r,p["start"],p["target"],p)
    auth=heavy.gate.authorize(assessed["checks"],r["stop"] is None and r["trace"][-1]["tick"]==p["ticks"],
                              assessed["final"],p["target"])
    if auth!=doc["authorization"] or assessed!=doc["assessment"]:
        raise ValueError("Changed release authorization")
    return auth["reinitialize_from"]


def audit():
    returned,fixture,reset,sockets,mid,excluded=map(io.pinned,(PARENT,heavy.control.RELAY,relay.RESET,relay.SOCKET,relay.MID,relay.socket.CONTROL))
    state=authorized_state(returned)
    if state is None:
        return dict(schema="daedalus.heavy_relay_successor.v1",source=PARENT,status="blocked_release",run=None)
    p=fixture["registration"]["body"]
    rp=returned["protocol"]
    ident=rp["identity"]
    original,=[r for r in fixture["rows"] if r["start"]["identity"]==ident]
    goal=p["selected_goal_m"]
    if (io.digest(p)!=fixture["registration"]["sha256"] or original["run"]["trace_sha256"]!=rp["next_trace"]
            or original["start"]["release_sha256"]!=io.digest(rp["target"]) or p["ticks"]!=64
            or any(p[k]!=rp[k] for k in ("payload_kg","rates_hz","limits","caps"))):
        raise ValueError("Different successor protocol")
    hist,train,query,_,policy,donor,prep=relay.socket.previous.registry()
    append=cap.parent.gate.prior.rack.ferrule.append_history
    hist=append(hist,[dict(goal_m=excluded["protocol"]["goal_m"],tool_m=r["tool_m"]) for r in excluded["rows"]])
    extras=[dict(goal_m=c["goal_m"],tool_m=v["tool_m"]) for c in sockets["registration"]["body"]["candidates"] for v in c["checks"]]
    extras.extend(dict(goal_m=l["goal_m"],tool_m=l["tool_m"]) for b in mid["branches"] for l in b["legs"] if "tool_m" in l)
    extras.extend(dict(goal_m=reset["protocol"]["task_goal_m"],tool_m=d["result"]["tool_m"]) for d in reset["rows"])
    hist=append(hist,extras)
    if io.digest(hist)!=p["history_sha256"] or io.digest(train)!=p["training_exclusion_sha256"] or policy["model_sha256"]!=p["model_sha256"]:
        raise ValueError("Changed exclusions or frozen model")
    bc,geo=sim.source.radial.bc,sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.66))
    if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or not arm.within_limits(state["q_rad"],tol=0):
        raise ValueError("Invalid achieved configuration")
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    starts=[(arm,tool,state,ident)]
    protocol=dict(sources=dict((PARENT,heavy.control.RELAY)),old_registration_sha256=fixture["registration"]["sha256"],
                  parent_trace_sha256=returned["run"]["trace_sha256"],starts=[dict(identity=ident,release_sha256=io.digest(state))],
                  **{k:p[k] for k in ("rates_hz","ticks","model_sha256","caps","limits","payload_kg","history_sha256","training_exclusion_sha256")})
    spacing,=cap.parent.gate.prior.rack.separation([goal],hist,train)
    gap=min(math.dist([g-t for g,t in zip(goal,tool)],r["delta_m"]) for r in train)
    try:
        sim.axis.edge.reject_overlap(goal,tool,hist)
        overlap=False
    except ValueError:
        overlap=True
    eligible=spacing["eligible"] and gap>=.004 and not overlap
    protocol.update(candidates=[dict(goal_m=goal,eligible=eligible)],selected_goal_m=goal if eligible else None,
                    spacing=spacing,training_delta_gap_m=gap,historical_overlap=overlap,tool_m=tool)
    receipt=dict(body=protocol,sha256=io.digest(protocol))
    row,=relay.socket.execute(receipt,starts,query,donor,prep)
    run=row["run"]
    duty=None
    if run is not None and run["checks"]["completed"]:
        m=heavy.control.duty.work.summarize(run)["metrics"]
        prefix_s=sum(reset["protocol"]["ticks"])/p["rates_hz"][0]+rp["ticks"]/rp["rates_hz"][0]
        rms=m["axes"][1]["rms_applied_nm"]
        duration=m["duration_s"]
        prefix_rms=math.sqrt((returned["actual_prefix_rms_nm"]**2*prefix_s+rms*rms*duration)/(prefix_s+duration))
        duty=dict(task_shoulder_rms_nm=rms,prefix_s=prefix_s+duration,prefix_shoulder_rms_nm=prefix_rms,
                  rms_budget_nm=rp["rms_cap_nm"],within_prefix_budget=prefix_rms<=rp["rms_cap_nm"])
    return dict(schema="daedalus.heavy_relay_successor.v1",registration=receipt,result=row,duty=duty,
                original=original["assessment"],scope="One reused synthetic relay goal from actual returned state; "
                "frozen model and gates. New execution; the remaining batch visits and returns are unobserved.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
