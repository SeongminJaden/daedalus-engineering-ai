"""Single 96-tick folded-rest preparation with the fixed four-millimetre shelf design."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_shelf_teacher_full_prefix as source

SHA = "1ca85cde01ca5e0b242a993464679796ada5b0a6c87534aaebb00af06f9c3184"
ARCHIVE = source.ARCHIVE.with_name("embodiment-shelf-teacher-slow-prefix-v1.json")
TICKS = 96


def shift_site_clock(rows):
    # The task simulator uses phase-local time. Its absolute labels use the
    # 64-tick preparation template, so translate only those absolute fields.
    extra = TICKS-64
    for row in rows:
        row["deadline_s"] += extra/32
        for phase in (row["run"],row["hold"]):
            if phase is not None:
                phase["start_tick"] += extra
                phase["deadline_s"] += extra/32
                for witness in phase["failed_pairs"]:
                    witness["tick"] += extra


def audit():
    prior=source.prior
    src=prior.source.pinned(source.ARCHIVE,SHA)
    model=prior.source.pinned(prior.source.ARCHIVE,prior.SHA)["model"]
    wall=source.shelf.transfer.wall
    arm=wall.section_arm(prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),-.02),(40,80,4))
    previous=src["preparation"]
    chosen,=[r for r in previous["starts"] if r["name"]==previous["selected"] and r["passes"]]
    start,end=src["folded_start_rad"],chosen["ik"]["retarget_q_rad"]
    baseline=previous["motion"]
    limits=src["limits"]
    if (wall.properties(arm)!=previous["properties"] or not previous["static_path"]["summary"]["sampled_pass"]
        or previous["selected"]!=wall.parent.seq.roster.seeds.select(previous["starts"])
        or baseline["ticks"]!=64 or baseline["checks"]["stress_pa"] or previous["released"]
        or baseline["initial"]["q_rad"]!=start or previous["static_path"]["rows"][-1]["q_rad"]!=end
        or prior.source.bc._digest(model)!=src["adapted_sha256"] or src["teacher_content_sha256"]!=prior.source.bc.teacher()["content_sha256"]
        or limits!=prior.LIMITS or (src["control_hz"],src["plant_hz"],src["kp"],src["kd"],src["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Baseline or fixed protocol mismatch")
    measure=source.retime.physics.schedule.stock_evaluator(arm)
    tcp=forward_kinematics(arm,end).tool_position().tolist()
    motion=source.supervisor.settled.prep.run(arm,measure,start,end,tcp,TICKS,limits)
    hold=None
    released=False
    if all(motion["checks"][k] for k in ("deadline","unclipped","travel","stock","stress_pa","displacement_m")):
        hold=source.supervisor.settled.phase(arm,measure,motion["terminal"],None,tcp,limits,TICKS)
        state=hold["terminal"]
        hold["terminal_joint_error_rad"]=float(max(abs(np.subtract(state["q_rad"],end))))
        hold["terminal_speed_rad_s"]=float(max(abs(np.array(state["qd_rad_s"]))))
        hold["checks"].update(terminal_joint=hold["terminal_joint_error_rad"]<=src["joint_endpoint_limit_rad"],
                              terminal_speed=hold["terminal_speed_rad_s"]<=src["terminal_speed_limit_rad_s"])
        released=all(v is True for v in hold["checks"].values())
    sites=source.sites(arm,model,src["task"]["xyz_m"][1:],dict(hold=hold,released=released),limits)
    shift_site_clock(sites)
    return dict(schema="daedalus.shelf_teacher_slow_prefix.v1",sources={source.ARCHIVE.name:SHA,prior.source.ARCHIVE.name:prior.SHA},
                design_sha256=previous["properties"]["design_sha256"],selected=previous["selected"],start_q_rad=start,
                end_q_rad=end,target_tcp_m=tcp,baseline=baseline,baseline_site_statuses=[r["status"] for r in src["sites"]],
                motion=motion,hold=hold,released=released,sites=sites,sequence_pass=all(r["status"]=="passed" for r in sites),
                **{k:src[k] for k in ("task","adapted_sha256","teacher_content_sha256","payload_kg","limits","kp","kd",
                                      "control_hz","plant_hz","joint_endpoint_limit_rad","terminal_speed_limit_rad_s")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
