"""One +10 µm wall sample on the registered original-reset indicator task."""
from . import embodiment_lower_wall_yaw_indicator as prior
from core.assembly import forward_kinematics

cap, io, yaw = prior.cap, prior.io, prior.yaw
SECTION = (40,80,3.61)


def audit():
    refs=(cap.NOMINAL,prior.LOW,yaw.source.parent.PREP,yaw.source.NOMINAL)
    nominal,lower,prep,donor=map(io.pinned,refs)
    task=nominal["task_protocol"]
    case=prep["cases"]["short"]
    initial={k:nominal["phases"]["movement"]["run"]["trace"][0][k] for k in yaw.source.base.STATE}
    if (nominal["section_mm"]!=[40,80,3.6] or lower["section_mm"]!=[40,80,3.59] or
            task["payload_kg"]!=.150 or task["payload_kg"]!=cap.previous.commissioning.payload.MASS or
            any(task[k]!=lower["task_protocol"][k] for k in ("goal_m","limits","caps","model_sha256","payload_kg")) or
            initial!=dict(q_rad=case["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=case["start_q_rad"]) or
            task["limits"]!=prep["limits"] or task["caps"]!=donor["caps"] or nominal["task_ticks"]!=64):
        raise ValueError("Incompatible original-reset protocol")
    bc,geo=yaw.sim.source.radial.bc,yaw.sim.source.transfer.wall
    base=bc._changed_forearm_length(bc.build_arm(),-.02)
    arm=geo.section_arm(base,SECTION)
    props=geo.properties(arm)
    if (geo.properties(geo.section_arm(base,nominal["section_mm"]))!=nominal["properties"] or
            forward_kinematics(arm,case["target_q_rad"]).tool_position().tolist()!=case["target_tcp_m"] or
            not arm.within_limits(initial["q_rad"],tol=0)):
        raise ValueError("Unmatched kinematics or nominal design")
    mass=nominal["identity"]["mass_kg"]+ (props["beam"]["mass_kg"]-nominal["properties"]["beam"]["mass_kg"])
    ident=dict(nominal["identity"],arm_sha256=props["design_sha256"],mass_kg=mass)
    task=dict(task,identity=ident)
    stock=yaw.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    forbidden={p["run"]["trace_sha256"] for d in (lower,nominal) for p in d["phases"].values()}
    forbidden.update(d["result"]["run"]["trace_sha256"] for d in (lower,nominal))
    state=initial
    phases={}
    for name,ticks in (("movement",64),("hold",16)):
        phases[name]=None
        if state is None:
            continue
        run=cap.previous.commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],ticks,
                                             ident["inertia_kg_m2"],prep)
        prior.check_run(run,state,ticks,forbidden)
        if run["checks"]["completed"] and run["source_reference_sha256"]!=nominal["phases"][name]["run"]["source_reference_sha256"]:
            raise ValueError("Different commissioning reference")
        state,failures=yaw.gated_phase(run,name,task["caps"],mass)
        phases[name]=dict(run=run,failures=failures,released=state is not None)
    if state is not None and any(state==d["release"] for d in (lower,nominal)):
        raise ValueError("Reused commissioning release")
    result=cap.previous.attempt(arm,stock,state,task,prep,donor)
    if result["run"] is not None:
        prior.check_run(result["run"],state,64,forbidden)
    return dict(schema="daedalus.upper_wall_indicator.v1",sources=dict(refs),section_mm=SECTION,offset_um=10,
                properties=props,identity=ident,reset=initial,phases=phases,release=state,
                release_sha256=io.digest(state) if state else None,result=result,task_protocol=task,ticks=[64,16,64],
                controls={w:d["result"]["assessment"] for w,d in (("3.59",lower),("3.60",nominal))},
                unobserved_upper_cells=["original_relay","yaw_indicator","yaw_relay"],
                scope="Independently commissioned synthetic upper-wall sample from original reset. Single indicator task; "
                      "remaining upper-wall cells and continuous tolerance performance unobserved.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
