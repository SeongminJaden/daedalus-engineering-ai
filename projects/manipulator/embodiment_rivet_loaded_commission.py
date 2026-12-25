"""Re-evaluate two ordered rivet inspections after actual 150 g commissioning."""
import json
from core.assembly import forward_kinematics
from . import embodiment_rail_sequence as rail
from . import embodiment_rail_axis_adapter as axis
from . import embodiment_connector_loaded_commission as commission
from . import embodiment_rivet_payload_transfer as prior_run

ring,br,prior,parent,ancestor,source = prior_run.ring,prior_run.br,prior_run.prior,prior_run.parent,prior_run.ancestor,rail.source
physical=prior_run.physical
GOALS=prior_run.GOALS
SHA="4779216e176aed3a34d23703c5aa008a9be9efa97df6a5b724398c67db192eea"
ARCHIVE=prior_run.ARCHIVE.with_name("embodiment-rivet-loaded-commission-v1.json")


def terminal(phase, gates):
    if phase is None:
        return None
    if source.digest(phase["trace"])!=phase["trace_sha256"]:
        raise ValueError("Invalid commissioning trace")
    if not all(phase["checks"].get(k) is True for k in gates):
        return None
    return {k:phase["trace"][-1][k] for k in rail.STATE}


def audit():
    pin = source.radial.previous.pinned
    conditional = pin(prior_run.ARCHIVE,SHA)
    selected_report = pin(ring.ARCHIVE,conditional["parent_sha256"])
    if selected_report["development"]["choices"]["joint"]!="4.0/fixed_gain" or source.digest(selected_report["development"])!=selected_report["development_sha256"]:
        raise ValueError("Changed development decision")
    bracket = pin(br.ARCHIVE, selected_report["parent_sha256"])
    clip = pin(prior.ARCHIVE,bracket["parent_sha256"])
    latch = pin(parent.ARCHIVE,clip["parent_sha256"])
    sealed = pin(ancestor.ARCHIVE,latch["parent_sha256"])
    previous = ancestor.previous
    composition = pin(previous.ARCHIVE,sealed["parent_sha256"])
    order = pin(previous.prior.ARCHIVE,composition["source_sha256"])
    shim = pin(previous.prior.parent.ARCHIVE,order["parent_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    corpus = [selected_report,bracket,clip,latch,sealed,composition,order,shim,*docs.values()]
    off = sealed["model"]
    old = docs[axis.ARCHIVE.name]["model"]
    if source.digest(off)!=sealed["model_sha256"] or source.digest(old)!=off["parent_sha256"]:
        raise ValueError("Invalid frozen weights")
    octant = docs[axis.learned.ARCHIVE.name]["model"]
    radial = docs[source.radial.ARCHIVE.name]["model"]
    earlier = docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    pair = docs[previous.prior.parent.prior.prior.wall.ARCHIVE.name]
    inertia = pair["rotor_inertia_kg_m2"]
    limits = sealed["limits"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    archived = docs[commission.ARCHIVE.name]
    prep_name = "embodiment-arch-commissioning-dynamics-v1.json"
    prep = pin(ARCHIVE.with_name(prep_name),archived["sources"][prep_name])
    short = prep["cases"]["short"]
    init = dict(q_rad=short["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=short["start_q_rad"])
    if (archived["payload_kg"]!=.150 or physical.MASS!=.150 or archived["limits"]!=limits or prep["limits"]!=limits
            or conditional["goals"]!=list(GOALS) or conditional["policy_sha256"]!=sealed["model_sha256"]):
        raise ValueError("Changed commissioning payload, task, policy or gates")
    cases = {}
    for wall,c in shim["cases"].items():
        arm = source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        ep = shim["episodes"][c["own_commissioned"]["episodes"][0]]
        release = ep["start"]
        if source.digest(release)!=c["own_commissioned"]["start_sha256"] or source.transfer.wall.properties(arm)["design_sha256"]!=ep["design_sha256"]:
            raise ValueError("Invalid release or arm")
        measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        prior_case = latch["cases"][wall]
        if (latch["kp_kd"]!={"baseline":[36,12],"fixed_gain":[64,16]} or latch["limits"]!=limits
                or latch["policy_sha256"]!=sealed["model_sha256"] or prior_case["release_sha256"]!=source.digest(release)):
            raise ValueError("Different controller, policy or release")
        previous_requests = []
        for task in (latch,clip):
            for w,episode in task["cases"].items():
                source_arm = source.transfer.wall.section_arm(donor,(40,80,float(w)))
                for q,goal in ((episode["first"]["run"]["trace"][0]["q_rad"],task["goals"][0]),
                               (episode["second_start"]["q_rad"],task["goals"][1])):
                    previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(source_arm,q).tool_position().tolist()))
        for w,r in bracket["cases"].items():
            arm_w = source.transfer.wall.section_arm(donor,(40,80,float(w)))
            for goal,leg in zip(bracket["goals"],r["legs"],strict=True):
                if leg["run"]:
                    previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(arm_w,leg["run"]["trace"][0]["q_rad"]).tool_position().tolist()))
        for w,episode in selected_report["cases"].items():
            prior_arm = source.transfer.wall.section_arm(donor,(40,80,float(w)))
            for q,goal in ((episode["first"]["run"]["trace"][0]["q_rad"],selected_report["goals"][0]),
                           (episode["handoff"]["q_rad"],selected_report["goals"][1])):
                previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(prior_arm,q).tool_position().tolist()))
        bank = axis.edge.exclusions([*corpus,previous_requests])
        def decide(state,goal):
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            axis.edge.reject_overlap(goal,tool,bank)
            d = axis.learned.adapter.infer(radial,earlier,tool,goal)
            for m,branch in ((octant,"octant_linear"),(old,"axis_augmented_linear"),(off,"off_axis_teacher_fit")):
                if d["command_m"] is None:
                    d = axis.learned.infer(d,m,tool,goal)
                    if d["command_m"] is not None:
                        d = dict(d,branch=branch)
            return d
        thin = archived["cases"][conditional["drive"]] if "drive" in conditional else archived["cases"][sealed["drive"]]
        if wall=="3.5":
            if archived["design_sha256"]!=ep["design_sha256"]:
                raise ValueError("Different archived thin-wall arm")
            move,hold=thin["movement"],thin["hold"]
        else:
            move=commission.phase(arm,measure,init,short["target_q_rad"],short["target_tcp_m"],64,inertia,prep)
            boundary=terminal(move,commission.commission.MOTION_GATES)
            hold=commission.phase(arm,measure,boundary,short["target_q_rad"],short["target_tcp_m"],16,inertia,prep) if boundary else None
        if ({k:move["trace"][0][k] for k in rail.STATE}!=init or
                (move["checks"]["completed"] and move["source_reference_sha256"]!=thin["movement"]["source_reference_sha256"])):
            raise ValueError("Wrong rest posture or commissioning motion")
        boundary=terminal(move,commission.commission.MOTION_GATES)
        if hold is not None and (boundary!={k:hold["trace"][0][k] for k in rail.STATE}
                or (hold["checks"]["completed"] and hold["source_reference_sha256"]!=thin["hold"]["source_reference_sha256"])):
            raise ValueError("Hold continuity or schedule mismatch")
        state=terminal(hold,("completed","unclipped","stock","stress_pa","displacement_m","tracking","terminal_joint","terminal_speed"))
        if wall=="3.5" and (state!=thin["release"] or source.digest(state)!=thin["release_sha256"]):
            raise ValueError("Invalid archived release")
        actual_start=state
        legs=[]
        for i,goal in enumerate(GOALS):
            leg=dict(goal_m=goal,start=state,status="blocked",decision=None,ik=None,run=None)
            legs.append(leg)
            if state is None:
                continue
            decision=decide(state,goal)
            leg.update(status="abstained",decision=decision)
            if decision["command_m"] is not None:
                ik=source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                leg.update(status="ik_failed",ik=ik)
                if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                    run=prior_run.replay(arm,measure,state,ik["retarget_q_rad"],goal,limits,inertia,inertia,.150,
                                         (36,12) if i==0 else (64,16))
                    leg.update(status="passed" if run["passed"] else "failed",run=run)
            state=previous.prior.handoff(leg)
        control=conditional["cases"][wall]["loads"]["150"]
        mass=source.transfer.wall.properties(arm)["beam"]["mass_kg"]
        cases[wall]=dict(design_sha256=ep["design_sha256"],commissioning_reused=wall=="3.5",movement=move,hold=hold,
                         release=actual_start,release_sha256=source.digest(actual_start) if actual_start else None,
                         conditional_release_sha256=conditional["cases"][wall]["release_sha256"],
                         conditional_evidence=control["evidence"],legs=legs,route_evidence=ring.evidence(*legs,mass))
    return dict(schema="daedalus.rivet_loaded_commission.v1",parent_sha256=SHA,
                prior_commission_sha256=shim["sources"][commission.ARCHIVE.name],prep_sha256=archived["sources"][prep_name],
                policy_sha256=sealed["model_sha256"],payload_kg=.150,commissioning_ticks=[64,16],deadlines_from_release_s=[.5,1.],
                goals=GOALS,limits=limits,kp_kd=[[36,12],[64,16]],forearm_mass_limit_kg=.36,route_stress_budget_pa=87000.,
                cases=cases,eligible_walls=[w for w,c in cases.items() if c["route_evidence"]["eligible"]])


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
