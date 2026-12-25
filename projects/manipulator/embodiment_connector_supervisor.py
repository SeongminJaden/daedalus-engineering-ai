"""Independent three-site connector inspection with the fixed abstention supervisor."""
import json

from core.assembly import forward_kinematics
from . import embodiment_fixture_edge_fallback as supervisor

edge = supervisor.edge
source = supervisor.source
panel = supervisor.panel
SHA = "3b8bf7460b71516233d297a3b790370611606dc4c80e9e264e73b5594c1997dc"
GOALS = {"center_mark":[.456,.186,.026],"keyway":[.459,.201,.025],"outer_tab":[.480,.215,.040]}
ARCHIVE = source.ARCHIVE.with_name("embodiment-connector-supervisor-v1.json")
MODES = ("baseline","octant","supervisor")


def dispatch(request, original, octant, teacher, run):
    """Only abstention can add a teacher command; share inherited outcomes exactly."""
    outcomes = {}
    for mode in MODES:
        if mode == "baseline":
            decision = original
        elif mode == "octant":
            decision = octant
            if decision==original:
                outcomes[mode] = outcomes["baseline"]
                continue
        else:
            decision = supervisor.fallback_decision(outcomes["octant"],request,teacher)
            if decision is None:
                outcomes[mode] = outcomes["octant"]
                continue
        outcomes[mode] = run(decision)
    return outcomes


def audit():
    pin = source.radial.previous.pinned
    development = pin(supervisor.ARCHIVE,SHA)
    fixture = pin(edge.ARCHIVE,supervisor.SHA)
    pins = {**fixture["sources"],edge.ARCHIVE.name:supervisor.SHA,supervisor.ARCHIVE.name:SHA}
    data = {n:pin(source.ARCHIVE.with_name(n),sha) for n,sha in fixture["sources"].items()}
    bank = edge.exclusions([*data.values(),fixture,development])
    sealed = data[edge.learned.ARCHIVE.name]
    model = sealed["model"]
    earlier = data["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"]
    base = data[source.radial.ARCHIVE.name]["model"]
    teacher = source.radial.bc.teacher()
    if (teacher!=development["teacher"] or development["source_sha256"]!=supervisor.SHA
            or source.digest(model)!=development["policy_sha256"] or source.digest(earlier)!=development["baseline_sha256"]
            or source.digest(base)!=earlier["base_sha256"]):
        raise ValueError("Changed frozen supervisor or constituent policy")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    if props["design_sha256"]!=development["design_sha256"] or development["limits"]!=fixture["limits"]:
        raise ValueError("Incompatible geometry or constraints")
    parents = data[edge.prior.PARENT]
    episodes = {panel.choice.AK10:parents["candidate"],panel.choice.AK80:data[panel.choice.PARENT]}
    parts = edge.prior.transfer.prior.sizing.references()
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    starts = {}
    for part,episode in episodes.items():
        state = edge.prior.release_state(episode,parents["rows"][part]["phase_trace_sha256"])
        if source.digest(state)!=development["cases"][part]["start_sha256"]:
            raise ValueError("Changed commissioning release")
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        for goal in GOALS.values():
            edge.reject_overlap(goal,tool,bank)
        starts[part] = state,tool
    cases = {}
    for part,episode in episodes.items():
        state,tool = starts[part]
        inertia = parts[part]["ideal_output_rotor_inertia_kg_m2"]
        evidence,summaries = {},{m:{} for m in MODES}
        task_runs = {}
        for name,goal in GOALS.items():
            req = dict(tool_xyz=tool,goal_xyz=goal)
            old = edge.learned.adapter.infer(base,earlier,tool,goal)
            adapted = edge.learned.infer(old,model,tool,goal)
            def run(decision):
                return edge.execute(arm,state,goal,decision,measure,inertia,fixture["limits"])
            outcomes = dispatch(req,old,adapted,teacher,run)
            labels = {}
            for mode,outcome in outcomes.items():
                key = source.digest(outcome["run"]) if outcome["run"] else None
                if key:
                    task_runs[key] = outcome["run"]
                labels[mode] = dict(decision=outcome["decision"],status=outcome["status"],ik=outcome["ik"],execution_sha256=key)
                summaries[mode][name] = panel.choice.summarize(dict(episode,task=outcome),parts[part],props["beam"]["mass_kg"],
                                                              shoulder,fixture["mass_cap_kg"])
            evidence[name] = dict(request=req,modes=labels)
        cases[part] = dict(start_sha256=source.digest(state),start=state,sites=evidence,executions=task_runs,site_summaries=summaries)
    decisions = {}
    for mode in MODES:
        rows = {p:panel.grouped(c["site_summaries"][mode],tuple(GOALS)) for p,c in cases.items()}
        decisions[mode] = dict(rows=rows,frontier=panel.choice.frontier(rows))
    return dict(schema="daedalus.connector_supervisor.v1",family="connector_face_inspection",split="authored_held_out",
                task_sha256=source.digest(GOALS),goals_m=GOALS,frame="world_coincident_with_arm_base",sources=pins,
                teacher_sha256=teacher["content_sha256"],policy_sha256=sealed["model_sha256"],baseline_sha256=source.digest(earlier),
                design_sha256=props["design_sha256"],overlap_bank_sha256=source.digest(bank),
                unique_prior_goals=len(bank[0]),unique_prior_displacements=len(bank[1]),limits=fixture["limits"],mass_cap_kg=fixture["mass_cap_kg"],
                deadline_from_release_s=.5,control_hz=32,plant_hz=256,payload_kg=.125,cases=cases,decisions=decisions,
                installed_hardware_selection=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
