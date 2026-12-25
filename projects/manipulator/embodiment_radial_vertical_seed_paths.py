"""Fixed first vertical command: assess four IK seeds and their straight static connections."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_vertical_commission as commission

radial, transfer = commission.radial, commission.transfer
PARENT = "d195adb35edfced7a4405d5506a948fbdae14a1758834db23fed40e5d65ba784"
ARCHIVE = commission.ARCHIVE.with_name("embodiment-radial-vertical-seed-paths-v1.json")


def choose(rows, require_path):
    eligible = [r for r in rows if r["passes"] and (not require_path or r["path"]["summary"]["sampled_pass"])]
    return min(eligible,key=lambda r:(r["from_start_norm_rad"],r["name"]))["name"] if eligible else None


def audit():
    src = radial.previous.pinned(commission.ARCHIVE,PARENT)
    first = src["subgoals"][0]
    starts = src["seed_rows"]
    start = next(r["ik"]["retarget_q_rad"] for r in starts if r["name"]==src["selected"])
    arm=transfer.wall.section_arm(radial.bc._changed_forearm_length(radial.bc.build_arm(),-.02),(40,80,3.5))
    props=transfer.wall.properties(arm)
    goal=first["decision"]["command_m"]
    if (props["design_sha256"]!=src["design_sha256"] or first["status"]!="failed"
            or first["reason"]!="static_endpoint_rejected" or first["decision"]["status"]!="issued"
            or forward_kinematics(arm,start).tool_position().tolist()!=first["request"]["tool_xyz"]):
        raise ValueError("Unexpected design, command, start or baseline")
    measure=transfer.settled.physics.schedule.stock_evaluator(arm)
    baseline_pairs=measure(dict(tick=8,q_rad=first["ik"]["retarget_q_rad"]))["pairs"]
    if radial.bc._digest(baseline_pairs)!=first["endpoint"]["stock_sha256"]:
        raise ValueError("Changed baseline endpoint contact")
    rows=transfer.wall.parent.screen(arm,measure,starts,dict(xyz_m=[goal]),src["limits"],src["payload_kg"])
    for row in rows:
        row["path"]=None
        ik=row["ik"]
        row["from_start_norm_rad"]=math.dist(start,ik["retarget_q_rad"]) if ik is not None else None
        if not row["passes"]:
            continue
        end=ik["retarget_q_rad"]
        path=[dict(index=i,q_rad=((1-i/16)*np.array(start)+(i/16)*np.array(end)).tolist()) for i in range(17)]
        samples=transfer.settled.prep.task.rest.sections.evaluate(arm,props,path,src)
        if samples[-1]["load"]!=row["static"] or samples[-1]["stock_sha256"]!=radial.bc._digest(row["stock"]):
            raise ValueError("Path endpoint mismatch")
        row["path"]=dict(samples=samples,summary=transfer.wall.waypoint.summarize(samples))
    return dict(schema="daedalus.radial_vertical_seed_paths.v1",source={commission.ARCHIVE.name:PARENT},
                task=src["task"],model_sha256=src["model_sha256"],design_sha256=src["design_sha256"],
                request=first["request"],decision=first["decision"],issued_command_sha256=radial.bc._digest(first["decision"]),
                start_q_rad=start,limits=src["limits"],payload_kg=src["payload_kg"],seeds=rows,
                control=dict(seed_q_rad=start,ik=first["ik"],endpoint=first["endpoint"],pairs=baseline_pairs),
                selected_endpoint=choose(rows,False),selected_sampled_connection=choose(rows,True),
                scope="Finite posture roster and 17 static samples per eligible connection; dynamic execution unassessed")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
