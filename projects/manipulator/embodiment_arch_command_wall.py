"""Fixed-clock wall comparison on the two-interior-edit arch command sequence."""
import json
import numpy as np
from core.assembly import forward_kinematics

from . import embodiment_arch_command_feedback as previous

family = previous.family
SOURCE = ("embodiment-arch-command-feedback-v1.json",
          "a8300e7d41581207bf000c9c0c3a78991db161c9e7cb60d88a87b393ae6df415")
WALLS_MM = (4, 2)


def verify_pair(base_arm, thin_arm, rows, parent):
    if family.digest(rows)!=parent["source_rows_sha256"]:
        raise ValueError("Unpaired waypoint sequence")
    for row, call in zip(rows,parent["calls"],strict=True):
        request = previous.adapter.make_request(row["observed_m"],row["goal_m"])
        response = previous.adapter.infer(request)
        if (request["request_sha256"]!=call["request_sha256"] or family.digest(response)!=call["response_sha256"]
                or response["command_target_xyz_m"]!=row["command_m"] or row["retained_q_rad"]!=call["retained_q_rad"]):
            raise ValueError("Changed frozen policy call or retained joints")
        q = row["retained_q_rad"]
        if not np.array_equal(forward_kinematics(base_arm,q).tool,forward_kinematics(thin_arm,q).tool):
            raise ValueError("Wall change altered task kinematics")


def study():
    load = family.base.retime.policy.segments.load
    source = load(*SOURCE)
    traces = load(*previous.lineage.SOURCE)
    group, = (g for g in traces["groups"] if g["source_record_id"]==source["source_record_id"])
    ref = family.bc._changed_forearm_length(family.bc.build_arm(),.02)
    thin = previous.dynamics.arch.wall.section_arm(ref,(50,70,2))
    if (source["design_sha256"]!=family.digest(ref.model_dump(mode="json")) or
            source["contract_sha256"]!=family.digest(previous.adapter.contract()) or
            source["source_task_id"]!=group["source_task_id"] or source["sources"][previous.lineage.SOURCE[0]]!=previous.lineage.SOURCE[1]):
        raise ValueError("Changed source design, contract or task")
    cases = {}
    for name, parent in source["variants"].items():
        rows = group["variants"][name]["rows"]
        verify_pair(ref,thin,rows,parent)
        dt = parent["segment_s"]
        runs = []
        for wall, arm in zip(WALLS_MM,(ref,thin),strict=True):
            if wall==4:
                run = parent["run"]
            else:
                run = previous.dynamics.simulate(arm,dict(rows=rows),dt,0.) if dt is not None else None
            peak = max((abs(x) for c in run["commands"] for x in c["requested_nm"]),default=None) if run else None
            runs.append(dict(wall_mm=wall,design_sha256=family.digest(arm.model_dump(mode="json")),
                             section=previous.dynamics.structure.section(arm),run=run,peak_requested_nm=peak))
        if dt is not None:
            base_clock = [s["time_s"] for s in runs[0]["run"]["sites"]]
            if base_clock!=[s["time_s"] for s in runs[1]["run"]["sites"]]:
                raise ValueError("Mismatched deadlines")
        cases[name] = dict(segment_s=dt,reference_timing=parent["timing"],frozen_calls_sha256=family.digest(parent["calls"]),
                           initial_q_rad=parent["initial_q_rad"],initial_qd_rad_s=parent["initial_qd_rad_s"],
                           source_rows_sha256=parent["source_rows_sha256"],targets_sha256=parent["targets_sha256"],runs=runs)
    return dict(schema="daedalus.arch_command_wall.v1",sources={**source["sources"],SOURCE[0]:SOURCE[1]},
                **{k:source[k] for k in ("adapter_protocol_sha256","contract_sha256","weights_sha256","checkpoint_sha256",
                    "checkpoint_file_sha256","policy","source_task_id","source_record_id","origin_m","split","ik_seed_rad",
                    "ik_seed_sha256","protocol")},variants=cases,
                scope="One edited synthetic arch route and its negative control; 4 mm archived baseline and 2 mm wall "
                      "replay at identical deadlines using matched controller and plant inertia. Unloaded; one integration "
                      "rate, sampled joint travel and beam response. No material allowable, contact or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
