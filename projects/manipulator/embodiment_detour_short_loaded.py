"""Replay short donor reference knots on the 4.5 mm short arm at known 125 g load."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_detour_loaded_retime as schedule
from . import embodiment_detour_loaded_gravity as gravity

loaded = schedule.loaded
parent = loaded.parent


def sources():
    pin = loaded.replay.DYNAMICS.paired.bundle.pinned
    nominal = pin(gravity.SOURCE,gravity.SHA)
    donor = pin(parent.release.hold.residual.SOURCE_PATH,parent.release.hold.residual.SOURCE_SHA)
    release = pin(parent.archive.SOURCE_PATH,parent.archive.SOURCE_SHA)
    stock = loaded.replay.ticks.parent.stock
    arm = stock._changed_forearm_length(stock.build_arm(),-.02)
    def identity():
        return loaded.digest(arm.model_dump(mode="json"))
    ids = donor["identities"]
    if identity()!=ids["donor"] or ids!=release["identities"] or ids["policy"]!=nominal["policy_sha256"]:
        raise ValueError("Frozen donor identity mismatch")
    arm.link("base_column").genome.section.outer_height_m=.15
    if identity()!=ids["plant"] or arm.link("forearm").genome.section.wall_thickness_m!=.004:
        raise ValueError("Original short-arm plant mismatch")
    arm.link("forearm").genome.section.wall_thickness_m=.0045
    rows=donor["rows"]
    first,second = [r["reference_knots"] for r in rows]
    if (release["source_sha256"]!=parent.release.hold.residual.SOURCE_SHA or release["route"]!=donor["route"] or
        second!=release["reference_knots"] or rows[1]["frozen_policy_command"]!=release["frozen_command"] or
        first[-1]!=second[0] or [r["goal_m"] for r in rows]!=nominal["goals_m"] or
        nominal["periods"]!=[list(p) for p in schedule.PERIODS] or nominal["payload_kg"]!=loaded.MASS):
        raise ValueError("Route, endpoint, load or clock mismatch")
    endpoints=[]
    for row in rows:
        xyz=forward_kinematics(arm,row["reference_knots"][-1]).tool_position()
        error=math.dist(xyz,row["frozen_policy_command"]["command_m"])
        if error>.001 or not all(arm.within_limits(q,tol=0.) for q in row["reference_knots"]):
            raise ValueError("Donor reference failed FK or travel check on candidate")
        endpoints.append(dict(command=row["frozen_policy_command"],achieved_fk_m=xyz.tolist(),command_error_m=error))
    return arm,nominal,donor,endpoints


def audit():
    arm,nominal,donor,endpoints=sources()
    first,second=[r["reference_knots"] for r in donor["rows"]]
    start=donor["rows"][0]["run"]["trace"][0]
    control_start=nominal["stages"][0]["run"]["trace"][0]
    if any(start[k]!=control_start[k] for k in ("q_rad","qd_rad_s")) or start["q_rad"]!=first[0]:
        raise ValueError("Unpaired initial state")
    q,v=map(np.array,(start["q_rad"],start["qd_rad_s"]))
    measure=schedule.stock_evaluator(arm)
    stages=[]
    release=None
    clock=0
    for i,(name,knots,periods) in enumerate(zip(("first","hold","second"),(first,[first[-1]],second),schedule.PERIODS)):
        control=[dict(reference_q_rad=loaded.reference(knots,periods,t)[0].tolist(),time_s=t/32) for t in range(sum(periods)+1)]
        run,beam=loaded.phase(arm,q,v,knots,periods,nominal["goals_m"][int(i==2)],control,nominal["protocol"])
        stock=[measure(r) for r in run["trace"]]
        stages.append(dict(stage=name,start_s=clock/32,run=run,beam=beam,stock=stock,metrics=parent.metrics(run,beam)))
        clock+=sum(periods)
        if not run["completed"]:
            break
        last=run["trace"][-1]
        q,v=map(np.array,(last["q_rad"],last["qd_rad_s"]))
        if name=="hold":
            release=parent.release.release_checks(dict(run=run,beam=beam,stock=stock,protocol=nominal["protocol"],hold_ticks=8))
            if not all(release.values()):
                break
    eligible=(len(stages)==3 and stages[-1]["run"]["goal_pass"] is True and all(
        s["run"]["completed"] and not s["metrics"]["clips"] and all(s["beam"]["checks"][k] for k in ("stress_pa","displacement_m"))
        and all(p["status"]=="positive_gap" for t in s["stock"] for p in t["pairs"]) for s in stages))
    return dict(schema="daedalus.detour_short_loaded.v1",nominal_source_sha256=gravity.SHA,
                donor_source_sha256=parent.release.hold.residual.SOURCE_SHA,donor_release_sha256=parent.archive.SOURCE_SHA,
                donor_ids=donor["identities"],design_sha256=loaded.digest(arm.model_dump(mode="json")),
                reference_sha256=loaded.digest([first,second]),nominal_reference_sha256=nominal["reference_sha256"],
                nominal_design_sha256=nominal["design_sha256"],route=donor["route"],forearm_length_m=arm.link("forearm").length_m,
                **{k:nominal[k] for k in ("goals_m","deadlines_s","periods","tcp_offset_m","payload_kg","policy_sha256")},
                controller_hz=32,plant_hz=256,limits={k:v for k,v in nominal["protocol"].items() if "limit" in k or "cap" in k},
                endpoint_checks=endpoints,stages=stages,release_checks=release,route_eligible=eligible,
                second_leg_status="executed" if len(stages)==3 else "blocked",nominal_eligible=nominal["route_eligible"],
                nominal_metrics=[s["metrics"] for s in nominal["stages"]])


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
