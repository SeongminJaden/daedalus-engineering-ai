"""Attempt the final three placement-02 subgoals from the 4 mm arm's achieved prefix."""
import json
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_wall_prefix as prefix

PARENT="0cdf696f4ddeaa2bb7cacfbfde8f380f7246d2942fc92396074810ad5a5c544a"
ARCHIVE=prefix.ARCHIVE.with_name("embodiment-radial-vertical-wall-suffix-v1.json")
paths=prefix.paths


def audit():
    pin=paths.radial.previous.pinned
    src=pin(prefix.ARCHIVE,PARENT)
    model_sha=paths.commission.composition.preflight.selection.first.RADIAL_SHA
    model=pin(paths.radial.ARCHIVE,model_sha)["model"]
    last=src["rows"][-1]
    trace=last["run"]["trace"]
    goals=[s["goal_m"] for s in src["successors"]]
    if (not src["prefix_passed"] or not all(s["status"]=="passed" for s in src["rows"]) or
            (last["deadline_s"],trace[-1]["tick"])!=(4.,48) or prefix.timing.digest(trace)!=last["run"]["trace_sha256"] or
            prefix.timing.digest(model)!=src["model_sha256"] or len(goals)!=3 or
            any(s["status"]!="unassessed_outside_scope" for s in src["successors"]) or
            (src["control_hz"],src["plant_hz"],src["payload_kg"],src["kp"],src["kd"])!=(32,256,.125,36,12)):
        raise ValueError("Prefix, action policy or schedule mismatch")
    arm=paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,4))
    props=paths.transfer.wall.properties(arm)
    if props!=src["properties"]:
        raise ValueError("Candidate section or design mismatch")
    initial={k:trace[-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    state=initial
    rows=[]
    active=True
    measure=prefix.timing.physics.schedule.stock_evaluator(arm)
    for i,goal in enumerate(goals):
        row=dict(site=4+i,goal_m=goal,ticks=40,deadline_s=4+(i+1)*1.25,
                 status="blocked",request=None,decision=None,ik=None,path=None,run=None)
        rows.append(row)
        if not active:
            continue
        active=False
        q=state["q_rad"]
        tool=forward_kinematics(arm,q).tool_position().tolist()
        row["request"]=dict(tool_xyz=tool,goal_xyz=goal)
        decision=paths.radial.predict(model,tool,goal)
        row["decision"]=decision
        if decision["command_m"] is None:
            row["status"]="abstained"
            continue
        seeds=[dict(name="carried_q",seed_rad=q,ik=last["ik"]["ik"])]
        candidate,=paths.transfer.wall.parent.screen(arm,measure,seeds,dict(xyz_m=[decision["command_m"]]),src["limits"],src["payload_kg"])
        row["ik"]=candidate
        if not candidate["passes"]:
            row["status"]="static_endpoint_failed"
            continue
        end=candidate["ik"]["retarget_q_rad"]
        route=prefix.path_rows(arm,props,q,end,src)
        row["path"]=route
        if not route["summary"]["sampled_pass"]:
            row["status"]="static_connection_failed"
            continue
        outcome=prefix.timing.replay(arm,state,end,40,goal,src["limits"],measure)
        active=outcome["passes"]
        row.update(status="passed" if active else "failed",run=outcome)
        state={k:outcome["trace"][-1][k] for k in initial}
    return dict(schema="daedalus.radial_vertical_wall_suffix.v1",sources={prefix.ARCHIVE.name:PARENT,paths.radial.ARCHIVE.name:model_sha},
                **{k:src[k] for k in ("task","model_sha256","properties","payload_kg","limits","control_hz","plant_hz","kp","kd",
                                      "prescribed_start","achieved_commissioning")},handoff=initial,prefix_terminal_trace_sha256=last["run"]["trace_sha256"],
                rows=rows,final_waypoint_passed=all(s["status"]=="passed" for s in rows),scope="Finite three-leg continuation from an achieved synthetic handoff")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
