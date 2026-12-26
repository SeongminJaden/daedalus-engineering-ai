"""Paired 150 g commissioning from one fixed alternate folded reset; reused indicator task."""
from . import embodiment_cap_plunger_transfer as cap

io,sim,source=cap.io,cap.sim,cap.source
SPLIT=("embodiment-grouped-lineage-split-v1.json","5ffb136feff7c6625909afa39f685550c636b3a6d156ce7faa80ee2007d0f936")
YAW_OFFSET_RAD=.04


def gated_phase(phase,name,caps,mass):
    gates=source.parent.commissioning.MOTION_GATES
    if name=="hold":
        gates=(*gates,"terminal_joint","terminal_speed","tracking")
    failed=[k for k in gates if phase["checks"].get(k) is not True]
    for k,value in (("requested_torque_nm",phase["peak_requested_nm"]),("stress_pa",phase["stress_pa"]),("mass_kg",mass)):
        if value>caps[k]:
            failed.append(k)
    handoff=source.parent.phase_handoff(phase,gates,caps,mass)
    if bool(failed)!=(handoff is None):
        raise ValueError("Commissioning gate mismatch")
    return handoff,failed


def audit():
    mid,heavy,prep,donor,split=map(io.pinned,(cap.NOMINAL,cap.previous.CONTROL,source.parent.PREP,source.NOMINAL,SPLIT))
    task=mid["task_protocol"]
    case=prep["cases"]["short"]
    reset_q=case["start_q_rad"].copy()
    reset_q[0]+=YAW_OFFSET_RAD
    reset=dict(q_rad=reset_q,qd_rad_s=[0.]*6,reference_q_rad=reset_q.copy())
    protocol=dict(reset=reset,yaw_offset_rad=YAW_OFFSET_RAD,designs=[mid["identity"],heavy["identity"]],
                  task_goal_m=task["goal_m"],model_sha256=task["model_sha256"],load_kg=task["payload_kg"],
                  ticks=[64,16,64],rates_hz=[32,256],caps=task["caps"],limits=task["limits"],
                  sources=dict((cap.NOMINAL,cap.previous.CONTROL,source.parent.PREP,source.NOMINAL,SPLIT)))
    seal=io.digest(protocol)
    if (cap.previous.commissioning.payload.MASS!=protocol["load_kg"] or heavy["limits"]!=prep["limits"]
            or heavy["caps"]!=task["caps"] or heavy["target_m"]!=task["goal_m"]):
        raise ValueError("Different loaded task")
    baseline_releases={r["release"] for r in split["records"]}
    baseline_traces={h for r in split["records"] for h in r["commission"]}
    for d in (mid,heavy):
        baseline_releases.add(io.digest(cap.verify_release(d)))
        baseline_traces.update(v["run"]["trace_sha256"] for v in d["phases"].values())
    rows=[]
    for wall,old in ((3.60,mid),(3.66,heavy)):
        bc,geo=sim.source.radial.bc,sim.source.transfer.wall
        arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,wall))
        ident=old["identity"]
        if geo.properties(arm)["design_sha256"]!=ident["arm_sha256"] or not arm.within_limits(reset_q,tol=0.):
            raise ValueError("Invalid plant or reset")
        state=reset
        phases={}
        stock=sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        for name,n in (("movement",64),("hold",16)):
            if state is None:
                phases[name]=None
                continue
            phase=cap.previous.commissioning.phase(arm,stock,state,case["target_q_rad"],case["target_tcp_m"],n,
                        ident["inertia_kg_m2"],prep)
            if any(phase["trace"][0][k]!=v for k,v in state.items()) or phase["trace_sha256"] in baseline_traces:
                raise ValueError("Discontinuous or reused trajectory")
            state,failures=gated_phase(phase,name,task["caps"],ident["mass_kg"])
            phases[name]=dict(run=phase,failures=failures)
        if state and io.digest(state) in baseline_releases:
            raise ValueError("Prior release reused")
        result=cap.previous.attempt(arm,stock,state,dict(task,identity=ident),prep,donor)
        if result["run"] and any(result["run"]["trace"][0][k]!=v for k,v in state.items()):
            raise ValueError("Different task start")
        rows.append(dict(wall_mm=wall,identity=ident,phases=phases,release=state,
                         release_sha256=io.digest(state) if state else None,result=result))
    return dict(schema="daedalus.independent_reset_pair.v1",protocol=protocol,protocol_sha256=seal,rows=rows,
                scope="Separate deterministic commissioning traces from a paired synthetic reset. Indicator goal, "
                      "models and commissioning target reused. No population estimate or fixture-disjoint split.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
