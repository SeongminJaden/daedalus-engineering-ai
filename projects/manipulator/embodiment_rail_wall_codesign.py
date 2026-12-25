"""Single inward-wall redesign with matched AK10 commissioning and ordered rail supervision."""
import json

from core.assembly import forward_kinematics
from . import embodiment_rail_start_comparison as prior

rail = prior.rail
source = prior.source
choice = prior.choice
commission = rail.edge.prior.commission
SHA = "052e69b41b2c64bf02ee34b3511facd07e7dc5fea66a68e6f3ea09dc7b572b40"
ARCHIVE = rail.ARCHIVE.with_name("embodiment-rail-wall-codesign-v1.json")
PART = choice.AK10


def summary(props, mass, limit, move, hold, legs):
    phases = [move] + ([hold] if hold else []) + [r["outcome"]["run"] for r in legs if r["outcome"] and r["outcome"]["run"]]
    passed = sum(r["status"]=="passed" for r in legs)
    combined = props["beam"]["mass_kg"] + mass
    complete = hold is not None and all(hold["checks"].values()) and passed==len(rail.SITES)
    return dict(passed_sites=passed,required_sites=len(rail.SITES),mission_pass=complete,combined_mass_kg=combined,
                mass_pass=combined<=limit,eligible=complete and combined<=limit,
                peak_requested_nm=max(p["peak_requested_nm"] for p in phases),peak_stress_pa=max(p["stress_pa"] for p in phases),
                peak_displacement_m=max(p["displacement_m"] for p in phases),min_sampled_gap_mm=min(p["min_gap_mm"] for p in phases),
                worst_site_error_m=max(r["outcome"]["run"]["terminal_error_m"] for r in legs) if complete else None)


def audit():
    pin = source.radial.previous.pinned
    previous = pin(prior.ARCHIVE,SHA)
    def read(name):
        return pin(rail.ARCHIVE.with_name(name),previous["sources"][name])
    archived = read(rail.ARCHIVE.name)
    control = read(rail.edge.prior.PARENT)["candidate"]
    prep_name = "embodiment-arch-commissioning-dynamics-v1.json"
    prep = pin(rail.ARCHIVE.with_name(prep_name),commission.PINS[prep_name])
    prep_case = prep["cases"]["short"]
    control_legs = archived["cases"][PART]["legs"]
    connector = read(rail.parent.ARCHIVE.name)
    original = read("embodiment-radial-lateral-adaptation-v1.json")["adapted_model"]
    radial = read(source.radial.ARCHIVE.name)["model"]
    octant = read(rail.edge.learned.ARCHIVE.name)["model"]
    teacher = source.radial.bc.teacher()
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arms = [source.transfer.wall.section_arm(donor,(40,80,w)) for w in (3.5,4.)]
    baseline,arm = arms
    a,b = [source.transfer.wall.properties(item) for item in arms]
    start = {k:control["movement"]["trace"][0][k] for k in rail.STATE}
    end = prep_case["target_q_rad"]
    goal = prep_case["target_tcp_m"]
    if (a["design_sha256"]!=archived["design_sha256"] or a["design_sha256"]==b["design_sha256"]
            or source.digest(octant)!=archived["policy_sha256"] or source.digest(original)!=connector["baseline_sha256"]
            or source.digest(radial)!=original["base_sha256"] or teacher["content_sha256"]!=archived["teacher_sha256"]
            or source.digest(rail.SITES)!=archived["task_sha256"] or start["q_rad"]!=prep_case["start_q_rad"]
            or prep["limits"]!=archived["limits"] or source.digest({k:control["hold"]["trace"][-1][k] for k in rail.STATE})!=archived["cases"][PART]["start_sha256"]
            or any(forward_kinematics(item,end).tool_position().tolist()!=goal for item in arms)):
        raise ValueError("Incompatible geometry, preparation, policy or source task")
    info = rail.edge.prior.transfer.prior.sizing.references()[PART]
    inertia = info["ideal_output_rotor_inertia_kg_m2"]
    measure = rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    move = commission.phase(arm,measure,start,end,goal,64,inertia,prep)
    if move["checks"]["completed"] and move["source_reference_sha256"]!=control["movement"]["source_reference_sha256"]:
        raise ValueError("Changed movement schedule")
    hold = released = None
    if all(move["checks"][k] for k in commission.MOTION_GATES):
        boundary = {k:move["trace"][-1][k] for k in rail.STATE}
        hold = commission.phase(arm,measure,boundary,end,goal,16,inertia,prep)
        if hold["checks"]["completed"] and hold["source_reference_sha256"]!=control["hold"]["source_reference_sha256"]:
            raise ValueError("Changed hold schedule")
        if all(hold["checks"].values()):
            released = {k:hold["trace"][-1][k] for k in rail.STATE}
    def step(state,target):
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        request = dict(tool_xyz=tool,goal_xyz=target)
        old = rail.edge.learned.adapter.infer(radial,original,tool,target)
        adapted = rail.edge.learned.infer(old,octant,tool,target)
        results = rail.parent.dispatch(request,old,adapted,teacher,
                    lambda decision:rail.edge.execute(arm,state,target,decision,measure,inertia,prep["limits"]))
        return dict(results["supervisor"],request=request,baseline_decision=old,octant_decision=adapted)
    legs = rail.sequence(released,step)
    cap = previous["mass_cap_kg"]
    decisions = {"3.5":summary(a,info["mass_kg"],cap,control["movement"],control["hold"],control_legs),
                 "4.0":summary(b,info["mass_kg"],cap,move,hold,legs)}
    return dict(schema="daedalus.rail_wall_codesign.v1",sources={prior.ARCHIVE.name:SHA,**previous["sources"],prep_name:commission.PINS[prep_name]},
                part=PART,rotor_inertia_kg_m2=inertia,payload_kg=.125,control_hz=32,plant_hz=256,task_sha256=archived["task_sha256"],
                limits=prep["limits"],mass_cap_kg=cap,teacher_sha256=teacher["content_sha256"],policy_sha256=archived["policy_sha256"],
                properties={"3.5":a,"4.0":b},summaries=decisions,eligible_wall_mm=[k for k,v in decisions.items() if v["eligible"]],
                candidate=dict(movement=move,hold=hold,released_state=released,legs=legs),hardware_selection=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
