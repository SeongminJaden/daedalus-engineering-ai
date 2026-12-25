"""Screen the registered seed alternatives for the 4 mm arm's blocked fourth subgoal."""
import json
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_wall_suffix as suffix

PARENT="210f20b295882eb36056c070444c393315c406cfc3f843254ae29b00b0db4bcb"
ARCHIVE=suffix.ARCHIVE.with_name("embodiment-radial-vertical-wall-fourth-seeds-v1.json")
prefix=suffix.prefix
third=prefix.second.first.third


def audit():
    pin=suffix.paths.radial.previous.pinned
    src=pin(suffix.ARCHIVE,PARENT)
    placement=pin(prefix.second.first.ARCHIVE,prefix.second.PARENT)
    control=src["rows"][0]
    state=src["handoff"]
    base=suffix.paths.radial.bc._changed_forearm_length(suffix.paths.radial.bc.build_arm(),-.02)
    arm=suffix.paths.transfer.wall.section_arm(base,(40,80,4))
    props=suffix.paths.transfer.wall.properties(arm)
    if (props!=src["properties"] or placement["task"]!=src["task"] or placement["model_sha256"]!=src["model_sha256"]
            or control["status"]!="static_endpoint_failed" or control["decision"]["status"]!="issued"
            or control["request"]["tool_xyz"]!=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            or control["goal_m"]!=control["request"]["goal_xyz"] or control["ik"]["seed_rad"]!=state["q_rad"]
            or control["ik"]["checks"]["clearance"] or len(placement["starts"])!=4):
        raise ValueError("Mismatched carried control, task or roster")
    result=third.execute(arm,props,state,control["goal_m"],control["decision"],dict(seed_rows=placement["starts"]),src)
    carried=result["seeds"][0]
    if any(carried[k]!=v for k,v in control["ik"].items()):
        raise ValueError("Carried-seed control differs")
    return dict(schema="daedalus.radial_vertical_wall_fourth_seeds.v1",sources={suffix.ARCHIVE.name:PARENT,
                prefix.second.first.ARCHIVE.name:prefix.second.PARENT},**{k:src[k] for k in ("task","properties","model_sha256",
                "limits","kp","kd","payload_kg","control_hz","plant_hz","handoff","prefix_terminal_trace_sha256","achieved_commissioning")},
                goal_m=control["goal_m"],request=control["request"],decision=control["decision"],carried_control_sha256=prefix.timing.digest(control["ik"]),
                start_s=4.,deadline_s=5.25,ticks=40,result=result,successor_runs=[],
                scope="One registered seed roster on one previously blocked command; no new policy inference")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
