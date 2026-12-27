"""Commission the archived 3.59 mm plant from the paired yaw reset, then query one indicator."""
from . import embodiment_independent_reset_pair as yaw
from . import embodiment_four_cell_wall_coverage as coverage

cap, io = yaw.cap, yaw.io
RESET = coverage.four.split.stations.RESET
LOW = (coverage.LOW,coverage.walls.PINS[coverage.LOW])
PREVIOUS = ("embodiment-lower-wall-relay-v1.json","77728440c7100f2f06aa69576f368329138d4160ebebb063e3d77bcc14c5d84c")


def check_run(run,state,ticks,forbidden):
    if (run["ticks"]!=ticks or io.digest(run["trace"])!=run["trace_sha256"] or run["trace_sha256"] in forbidden
            or any(run["trace"][0][k]!=v for k,v in state.items())):
        raise ValueError("Changed, shared or discontinuous trajectory")


def audit():
    low,baseline,old,prep,donor=map(io.pinned,(LOW,RESET,PREVIOUS,yaw.source.parent.PREP,yaw.source.NOMINAL))
    p=baseline["protocol"]
    task=low["task_protocol"]
    nominal,=[r for r in baseline["rows"] if r["wall_mm"]==3.60]
    case=prep["cases"]["short"]
    reset_q=list(case["start_q_rad"])
    reset_q[0]+=.04
    if (io.digest(p)!=baseline["protocol_sha256"] or p["ticks"]!=[64,16,64] or p["rates_hz"]!=[32,256]
            or p["reset"]!=dict(q_rad=reset_q,qd_rad_s=[0.]*6,reference_q_rad=reset_q)
            or p["task_goal_m"]!=task["goal_m"] or p["load_kg"]!=task["payload_kg"] or p["load_kg"]!=.15
            or cap.previous.commissioning.payload.MASS!=p["load_kg"] or low["section_mm"]!=[40,80,3.59]
            or any(task[k]!=p[k] for k in ("model_sha256","caps","limits"))
            or low["identity"]!=old["result"]["start"]["identity"] or task["identity"]!=low["identity"]):
        raise ValueError("Changed reset, physical protocol or wall identity")
    bc,geo=yaw.sim.source.radial.bc,yaw.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),low["section_mm"])
    if geo.properties(arm)!=low["properties"] or not arm.within_limits(reset_q,tol=0):
        raise ValueError("Invalid changed plant or initial configuration")
    stock=yaw.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    forbidden={r["run"]["trace_sha256"] for d in [low,*baseline["rows"]] for r in d["phases"].values()}
    forbidden.update(d["result"]["run"]["trace_sha256"] for d in [low,*baseline["rows"]])
    forbidden.add(old["result"]["run"]["trace_sha256"])
    state=p["reset"]
    phases={}
    for phase,ticks in zip(("movement","hold"),p["ticks"][:2],strict=True):
        phases[phase]=None
        if state is None:
            continue
        run=cap.previous.commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],ticks,
                                             low["identity"]["inertia_kg_m2"],prep)
        check_run(run,state,ticks,forbidden)
        state,failures=yaw.gated_phase(run,phase,task["caps"],low["identity"]["mass_kg"])
        phases[phase]=dict(run=run,failures=failures,released=state is not None)
    if state is not None and any(state==d["release"] for d in [low,*baseline["rows"]]):
        raise ValueError("Shared release")
    result=cap.previous.attempt(arm,stock,state,task,prep,donor)
    if result["run"] is not None:
        check_run(result["run"],state,64,forbidden)
    return dict(schema="daedalus.lower_wall_yaw_indicator.v1",sources=dict((LOW,RESET,PREVIOUS,yaw.source.parent.PREP,yaw.source.NOMINAL)),
                protocol_sha256=baseline["protocol_sha256"],reset=p["reset"],identity=low["identity"],task_protocol=task,
                ticks=p["ticks"],phases=phases,release=state,release_sha256=io.digest(state) if state else None,result=result,
                control_assessment=nominal["result"]["assessment"],unobserved_lower_cells=["yaw_relay"],
                scope="Reused synthetic indicator. Own commissioning from +0.04 rad yaw reset. One minus-ten-micrometre sample.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
