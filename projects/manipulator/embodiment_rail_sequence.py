"""Two ordered rail-inspection marks with achieved-state handoff and the frozen connector supervisor."""
import json

from core.assembly import forward_kinematics
from . import embodiment_connector_supervisor as parent

edge = parent.edge
source = parent.source
SHA = "d53cfcd7cac345e04e8f6bfa004ed2e5952d475693d1fbe9174a851f877d708f"
SITES = (("entry_mark",[.449,.199,.022]),("exit_mark",[.461,.188,.031]))
ARCHIVE = source.ARCHIVE.with_name("embodiment-rail-sequence-v1.json")
STATE = edge.prior.commission.STATE


def sequence(start,step):
    """Carry actual state only when the preceding leg passes every source gate."""
    state = start
    rows = []
    for i,(name,goal) in enumerate(SITES):
        row = dict(site=name,goal_m=goal,deadline_s=(i+1)/2,status="blocked",start=None,outcome=None)
        rows.append(row)
        if state is None:
            continue
        outcome = step(state,goal)
        row.update(start=state,outcome=outcome,status=outcome["status"])
        state = None
        run = outcome.get("run")
        if run is not None and any(run["trace"][0][k]!=row["start"][k] for k in STATE):
            raise ValueError("Broken phase boundary")
        if outcome["status"]=="passed":
            if run is None or not all(v is True for v in run["checks"].values()) or run["trace"][-1]["tick"]!=16:
                raise ValueError("Invalid handoff after unverified phase")
            state = {k:run["trace"][-1][k] for k in STATE}
    return rows


def audit():
    pin = source.radial.previous.pinned
    connector = pin(parent.ARCHIVE,SHA)
    data = {n:pin(parent.ARCHIVE.with_name(n),s) for n,s in connector["sources"].items()}
    bank = edge.exclusions([connector,*data.values()])
    old = data["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    base = data[source.radial.ARCHIVE.name]["model"]
    octant = data[edge.learned.ARCHIVE.name]["model"]
    teacher = source.radial.bc.teacher()
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if (source.transfer.wall.properties(arm)["design_sha256"]!=connector["design_sha256"]
            or source.digest(old)!=connector["baseline_sha256"] or source.digest(octant)!=connector["policy_sha256"]
            or source.digest(base)!=old["base_sha256"] or teacher["content_sha256"]!=connector["teacher_sha256"]):
        raise ValueError("Frozen geometry or supervisor mismatch")
    for _,goal in SITES:
        if tuple(goal) in bank[0]:
            raise ValueError("Repeated earlier target")
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    parts = edge.prior.transfer.prior.sizing.references()
    cases = {}
    for part,c in connector["cases"].items():
        start = c["start"]
        if source.digest(start)!=c["start_sha256"]:
            raise ValueError("Unverified release")
        inertia = parts[part]["ideal_output_rotor_inertia_kg_m2"]
        def step(state,goal):
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            edge.reject_overlap(goal,tool,bank)
            request = dict(tool_xyz=tool,goal_xyz=goal)
            original = edge.learned.adapter.infer(base,old,tool,goal)
            adapted = edge.learned.infer(original,octant,tool,goal)
            outcomes = parent.dispatch(request,original,adapted,teacher,
                        lambda decision:edge.execute(arm,state,goal,decision,measure,inertia,connector["limits"]))
            result = dict(outcomes["supervisor"])
            result.update(request=request,baseline_decision=original,octant_decision=adapted)
            return result
        rows = sequence(start,step)
        cases[part] = dict(start_sha256=c["start_sha256"],legs=rows,passes=sum(r["status"]=="passed" for r in rows),
                           required=len(SITES),sequence_pass=all(r["status"]=="passed" for r in rows))
    return dict(schema="daedalus.rail_sequence.v1",family="ordered_rail_inspection",split="authored_evaluation",
                ordered_targets=SITES,task_sha256=source.digest(SITES),frame=connector["frame"],payload_kg=connector["payload_kg"],
                policy_sha256=connector["policy_sha256"],teacher_sha256=connector["teacher_sha256"],design_sha256=connector["design_sha256"],
                sources={parent.ARCHIVE.name:SHA,**connector["sources"]},control_hz=32,plant_hz=256,limits=connector["limits"],
                deadlines_from_release_s=[.5,1.],overlap_bank_sha256=source.digest(bank),cases=cases,hardware_evaluation=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
