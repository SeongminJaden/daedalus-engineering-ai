"""One deterministic teacher/IK fallback after an archived fixture-edge policy abstention."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_octant_fixture_edge as edge

source = edge.source
panel = edge.panel
SHA = "ba18775b0bedd10b64fe5f0eac21d6f89b1cfb0fc5c1cdebcd88f1e417a1b7f7"
ARCHIVE = source.ARCHIVE.with_name("embodiment-fixture-edge-fallback-v1.json")


def fallback_decision(policy_result, request, teacher):
    if policy_result["status"] != "abstained":
        return None
    if (policy_result["decision"]["command_m"] is not None or policy_result["run"] is not None
            or policy_result["ik"] is not None):
        raise ValueError("Contradictory abstention evidence")
    if (teacher["content_sha256"] != source.radial.bc.TEACHER_HASH or teacher["mapping"] != "gain_times_goal_minus_tool"
            or teacher["gain"] != 1. or teacher["action"]["unit"] != "m" or teacher["action"]["frame"] != "arm_base"):
        raise ValueError("Changed deterministic teacher")
    tool,goal = np.array(request["tool_xyz"]), np.array(request["goal_xyz"])
    if tool.shape != (3,) or goal.shape != (3,) or not np.isfinite([tool,goal]).all():
        raise ValueError("Invalid Cartesian request")
    delta = teacher["gain"]*(goal-tool)
    return dict(status="issued",branch="deterministic_teacher_fallback",teacher_sha256=teacher["content_sha256"],
                delta_m=delta.tolist(),command_m=(tool+delta).tolist())


def audit():
    pin = source.radial.previous.pinned
    teacher = source.radial.bc.teacher()
    frozen = pin(edge.ARCHIVE,SHA)
    def read(name):
        return pin(source.ARCHIVE.with_name(name),frozen["sources"][name])
    choice = panel.choice
    parents,ak80 = read(edge.prior.PARENT),read(choice.PARENT)
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    if (props["design_sha256"]!=frozen["design_sha256"] or frozen["goal_group_sha256"]!=source.digest(edge.GOALS)
            or frozen["frame"]!="world_coincident_with_arm_base" or frozen["limits"]!=ak80["limits"]):
        raise ValueError("Incompatible plant or fixture")
    parts = edge.prior.transfer.prior.sizing.references()
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder"]
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cases,rows = {},{}
    for part,episode in ((choice.AK10,parents["candidate"]),(choice.AK80,ak80)):
        old = frozen["cases"][part]
        state = edge.prior.release_state(episode,parents["rows"][part]["phase_trace_sha256"])
        if state!=old["start"] or source.digest(state)!=old["start_sha256"]:
            raise ValueError("Changed release")
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        sites,summaries = {},{}
        for name,goal in edge.GOALS.items():
            record = old["sites"][name]
            previous = record["baseline"] if record["reused_baseline"] else record["octant"]
            request = dict(tool_xyz=tool,goal_xyz=goal)
            if record["request"]!=request:
                raise ValueError("Changed scored request")
            decision = fallback_decision(previous,request,teacher)
            new = None
            if decision is None:
                summary = old["site_summaries"]["octant"][name]
            else:
                new = edge.execute(arm,state,goal,decision,measure,parts[part]["ideal_output_rotor_inertia_kg_m2"],frozen["limits"])
                summary = choice.summarize(dict(episode,task=new),parts[part],props["beam"]["mass_kg"],shoulder,frozen["mass_cap_kg"])
            summaries[name] = summary
            sites[name] = dict(original_status=previous["status"],original_sha256=source.digest(previous),
                               command_source="archived_policy" if decision is None else "deterministic_teacher",
                               request=request,new_execution=new,summary=summary)
        cases[part] = dict(start_sha256=old["start_sha256"],sites=sites)
        rows[part] = panel.grouped(summaries,tuple(edge.GOALS))
    return dict(schema="daedalus.fixture_edge_fallback.v1",source_sha256=SHA,source_split=frozen["split"],
                evaluation_use="reused_development",family=frozen["family"],goals_m=edge.GOALS,
                goal_group_sha256=frozen["goal_group_sha256"],policy_sha256=frozen["policy_sha256"],
                baseline_sha256=frozen["baseline_sha256"],teacher=teacher,limits=frozen["limits"],design_sha256=props["design_sha256"],
                mass_cap_kg=frozen["mass_cap_kg"],deadline_from_release_s=.5,payload_kg=.125,control_hz=32,plant_hz=256,
                cases=cases,original=frozen["decisions"],supervisor=dict(rows=rows,frontier=choice.frontier(rows)),
                independent_supervisor_evaluation=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
