"""Commission the 3.61 mm arm from the fixed yaw reset and execute one indicator mark."""
from . import embodiment_upper_wall_relay as prior
from . import embodiment_lower_wall_yaw_relay as lower

cap, io, yaw = prior.cap, prior.io, prior.upper.yaw
CONTROL = ("embodiment-upper-wall-relay-v1.json","f676cd7ab21a3371ed99c0e36054beaa42b40581abcba4fd417d780797d06afc")


def audit():
    refs=(prior.UPPER,CONTROL,lower.YAW,prior.upper.prior.RESET,yaw.source.parent.PREP,yaw.source.NOMINAL)
    plant,old_relay,low,reset,prep,donor=map(io.pinned,refs)
    p=reset["protocol"]
    task=plant["task_protocol"]
    ident=plant["identity"]
    nominal,=[r for r in reset["rows"] if r["wall_mm"]==3.60]
    case=prep["cases"]["short"]
    start=list(case["start_q_rad"])
    start[0]+=.04
    if (io.digest(p)!=reset["protocol_sha256"] or p["reset"]!=dict(q_rad=start,reference_q_rad=start,qd_rad_s=[0.]*6)
            or low["reset"]!=p["reset"] or low["protocol_sha256"]!=reset["protocol_sha256"] or p["ticks"]!=[64,16,64]
            or p["rates_hz"]!=[32,256] or p["load_kg"]!=task["payload_kg"] or p["load_kg"]!=.15
            or p["load_kg"]!=cap.previous.commissioning.payload.MASS or p["task_goal_m"]!=task["goal_m"]
            or any(p[k]!=task[k] or task[k]!=low["task_protocol"][k] for k in ("model_sha256","caps","limits"))
            or plant["section_mm"]!=list(prior.upper.SECTION) or ident!=task["identity"] or ident!=old_relay["identity"]):
        raise ValueError("Different yaw reset, task, wall or load")
    bc,geo=yaw.sim.source.radial.bc,yaw.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),plant["section_mm"])
    if geo.properties(arm)!=plant["properties"] or not arm.within_limits(start,tol=0):
        raise ValueError("Unexpected upper-wall geometry or initial pose")
    stock=yaw.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    controls=[plant,old_relay,low,*reset["rows"]]
    forbidden={x["run"]["trace_sha256"] for d in controls for x in d["phases"].values()}
    forbidden.update(d["result"]["run"]["trace_sha256"] for d in controls)
    state=p["reset"]
    phases={}
    for name,ticks in zip(("movement","hold"),p["ticks"][:2],strict=True):
        phases[name]=None
        if state is None:
            continue
        run=cap.previous.commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],ticks,
                                            ident["inertia_kg_m2"],prep)
        prior.upper.prior.check_run(run,state,ticks,forbidden)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=low["phases"][name]["run"]["source_reference_sha256"]:
            raise ValueError("Different registered reference")
        state,failures=yaw.gated_phase(run,name,task["caps"],ident["mass_kg"])
        phases[name]=dict(run=run,released=state is not None,failures=failures)
    if state is not None and any(state==d["release"] for d in controls):
        raise ValueError("Reused release")
    result=cap.previous.attempt(arm,stock,state,task,prep,donor)
    if result["run"] is not None:
        prior.upper.prior.check_run(result["run"],state,64,forbidden)
    return dict(schema="daedalus.upper_wall_yaw_indicator.v1",sources=dict(refs),protocol_sha256=reset["protocol_sha256"],
                reset=p["reset"],identity=ident,section_mm=plant["section_mm"],offset_um=10,task_protocol=task,ticks=p["ticks"],
                phases=phases,release=state,release_sha256=io.digest(state) if state else None,result=result,
                controls={"3.59":low["result"]["assessment"],"3.60":nominal["result"]["assessment"]},
                unobserved_upper_cells=["yaw_relay"],scope="One discrete wall sample on a reused synthetic indicator. "
                      "Fresh yaw commissioning; no continuous tolerance or batch-duty inference.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
