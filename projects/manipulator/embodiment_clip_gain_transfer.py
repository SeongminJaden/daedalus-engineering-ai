"""Transfer the sealed joint-feedback gain pair to two new ordered clip-plate marks."""
import json
from core.assembly import forward_kinematics
from . import embodiment_latch_gain_transfer as parent

ancestor,axis,source,rail = parent.ancestor,parent.axis,parent.source,parent.rail
SHA = "89474bf16b849ad25c6b8422d4eba15ff1b2767e1e365b4baf570269d0278656"
GOALS = ([.4576,.1684,.0241],[.4394,.1888,.0253])
ARCHIVE = parent.ARCHIVE.with_name("embodiment-clip-gain-transfer-v1.json")


def audit():
    pin = source.radial.previous.pinned
    latch = pin(parent.ARCHIVE,SHA)
    sealed = pin(ancestor.ARCHIVE,latch["parent_sha256"])
    previous = ancestor.previous
    composition = pin(previous.ARCHIVE,sealed["parent_sha256"])
    order = pin(previous.prior.ARCHIVE,composition["source_sha256"])
    shim = pin(previous.prior.parent.ARCHIVE,order["parent_sha256"])
    docs = {n:pin(ARCHIVE.with_name(n),h) for n,h in shim["sources"].items()}
    corpus = [latch,sealed,composition,order,shim,*docs.values()]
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
        for prior_wall,prior_run in latch["cases"].items():
            for q,goal in ((prior_run["first"]["run"]["trace"][0]["q_rad"],latch["goals"][0]),
                           (prior_run["second_start"]["q_rad"],latch["goals"][1])):
                # Both wall variants have identical exterior geometry and joint frames.
                previous_arm = source.transfer.wall.section_arm(donor,(40,80,float(prior_wall)))
                previous_requests.append(dict(goal_xyz=goal,tool_xyz=forward_kinematics(previous_arm,q).tool_position().tolist()))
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
        first = rail.edge.execute(arm,release,GOALS[0],decide(release,GOALS[0]),measure,inertia,limits)
        boundary = previous.prior.handoff(dict(first,start=release))
        rows = {}
        decision = ik = None
        if boundary is not None:
            decision = decide(boundary,GOALS[1])
            baseline = rail.edge.execute(arm,boundary,GOALS[1],decision,measure,inertia,limits)
            ik = baseline["ik"]
            rows["baseline"] = dict(status=baseline["status"],run=baseline["run"])
            if baseline["run"] is not None:
                run = parent.replay(arm,measure,boundary,ik["retarget_q_rad"],GOALS[1],limits,inertia,inertia)
                rows["fixed_gain"] = dict(status="passed" if run["passed"] else "failed",run=run)
            else:
                rows["fixed_gain"] = dict(rows["baseline"])
        else:
            rows = {name:dict(status="blocked",run=None) for name in ("baseline","fixed_gain")}
        cases[wall] = dict(release_sha256=source.digest(release),design_sha256=ep["design_sha256"],first=first,
                           second_start=boundary,second_policy_decision=decision,second_ik=ik,second=rows)
    return dict(schema="daedalus.clip_gain_transfer.v1",parent_sha256=SHA,policy_sha256=sealed["model_sha256"],
                split="predeclared_authored_evaluation",family="ordered_clip_plate_inspection",goals=GOALS,task_sha256=source.digest(GOALS),
                deadlines_s=[.5,1.],kp_kd=dict(baseline=[36,12],fixed_gain=[64,16]),limits=limits,payload_kg=sealed["payload_kg"],
                drive=sealed["drive"],cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
