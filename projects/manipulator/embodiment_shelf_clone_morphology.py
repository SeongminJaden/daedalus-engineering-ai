"""Transfer a frozen Cartesian clone between verified short and nominal shelf arms."""
import json
import math

from core.assembly import forward_kinematics
from . import embodiment_shelf_clone_sequence as sequence

SHA = "35c4d5539a5cc525221f529fd4f8cd0c02ae2faa07c3546284769bc165d3cbcc"
ARCHIVE = sequence.ARCHIVE.with_name("embodiment-shelf-clone-morphology-v1.json")
first = sequence.first
digest = sequence.loaded.digest


def audit():
    pin = first.source.prior.bundle.pinned
    short = pin(sequence.ARCHIVE,SHA)
    policy = pin(first.source.ARCHIVE,first.SHA)
    entry = pin(first.handoff.SOURCE,first.handoff.SHA)
    short_arm, nominal_source, *_ = sequence.sites.short.sources()
    arm = sequence.loaded.assembly()
    design = digest(arm.model_dump(mode="json"))
    seeds = dict(first.first.timing.prior.via.direct.postures.precedent.seeds(entry["start_q_rad"]))
    same = ("task","split","source_task_id","source_record_id","limits","controller_hz","plant_hz","kp","kd","payload_kg")
    if (any(short[k]!=entry[k] for k in same) or short["absolute_deadlines_s"]!=[3.,7.5,12.]
            or entry["start_q_rad"]!=policy["seed_q_rad"] or seeds["elbow_reflected"]!=entry["ik_seed_q_rad"]
            or entry["start_qd_rad_s"]!=[0.]*6 or short["policy_sha256"]!=digest(policy["model"])
            or digest(short_arm.model_dump(mode="json"))!=short["design_sha256"] or design!=nominal_source["design_sha256"]
            or not math.isclose(arm.link("forearm").length_m-short_arm.link("forearm").length_m,.02,abs_tol=1e-12)
            or arm.link("forearm").genome.section!=short_arm.link("forearm").genome.section):
        raise ValueError("Mismatched shelf protocol or morphology")
    goals=[r["goal_m"] for r in short["rows"]]
    seed=entry["start_q_rad"]
    tool=forward_kinematics(arm,seed).tool_position().tolist()
    request=dict(tool_xyz=tool,goal_xyz=goals[0],model_sha256=short["policy_sha256"],design_sha256=design)
    decision=first.source.prior.issue(policy["model"],tool,goals[0])
    # Supply the common task protocol; the arm argument owns FK, IK, inertias and CAD.
    protocol={k:entry[k] for k in ("goal_m","ik_seed_q_rad","start_q_rad","start_qd_rad_s","periods","limits")}
    attempt=first.execute(arm,protocol,decision)
    abstained=attempt["status"]=="abstained"
    rows=[dict(site=0,goal_m=goals[0],request=request,request_sha256=digest(request),decision=decision,
               status="abstained" if abstained else ("passed" if attempt["passes"] else "failed"),
               command_to_goal_m=None if abstained else math.dist(decision["command_target_xyz_m"],goals[0]),
               run=None if abstained else attempt)]
    rows+=sequence.advance(arm,policy["model"],goals,attempt,short["limits"])
    ng=sequence.sites.short.gravity
    return dict(schema="daedalus.shelf_clone_morphology.v1",sources={sequence.ARCHIVE.name:SHA,
                first.source.ARCHIVE.name:first.SHA,first.handoff.SOURCE.name:first.handoff.SHA,ng.SOURCE.name:ng.SHA},
                **{k:short[k] for k in same},policy_sha256=short["policy_sha256"],common_seed_rad=seed,
                common_start_velocity_rad_s=entry["start_qd_rad_s"],deadlines_s=short["absolute_deadlines_s"],
                short=dict(design_sha256=short["design_sha256"],forearm_length_m=short_arm.link("forearm").length_m,
                           sequence_pass=short["sequence_pass"],start_tcp_m=short["rows"][0]["request"]["tool_xyz"],
                           rows=[dict(site=r["site"],status=r["status"],gate_distance_m=r["decision"]["max_signed_facet_distance_m"],
                                      error_m=r["run"]["achieved_to_goal_m"],checks=r["run"]["checks"]) for r in short["rows"]]),
                nominal=dict(design_sha256=design,forearm_length_m=arm.link("forearm").length_m,
                             start_tcp_m=tool,rows=rows,sequence_pass=all(r["status"]=="passed" for r in rows)))


if __name__=="__main__":
    print(json.dumps(audit(),indent=2,sort_keys=True,allow_nan=False))
