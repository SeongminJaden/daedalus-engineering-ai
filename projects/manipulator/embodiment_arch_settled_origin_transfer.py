"""Transfer the fixed settled preparation protocol to the second registered arch origin."""
import json

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_settled_handoff as settled

SHA = "20a6abc2b3a56a9b7f97b9b50a7c777fa7efc4b88ff404cbed4e33fb3fe1018c"
ARCHIVE = settled.ARCHIVE.with_name("embodiment-arch-settled-origin-transfer-v1.json")
ORIGIN = [.475,.200,.040]
wall = settled.prep.task.wall
prior = settled.prior


def evaluate(arm, task, seeds, folded, model, protocol):
    props = wall.properties(arm)
    measure = settled.physics.schedule.stock_evaluator(arm)
    limits = protocol["limits"]
    starts = wall.parent.screen(arm,measure,seeds,task,limits,protocol["payload_kg"])
    selected = wall.parent.seq.roster.seeds.select(starts)
    result = dict(properties=props,starts=starts,selected=selected,static_path=None,motion=None,hold=None,released=False)
    goals = task["xyz_m"][1:]
    state = None
    reason = "no_qualifying_start"
    if selected is not None:
        chosen = next(r for r in starts if r["name"] == selected)
        target = chosen["ik"]["retarget_q_rad"]
        path = [dict(index=i,q_rad=((1-i/16)*np.array(folded)+(i/16)*np.array(target)).tolist()) for i in range(17)]
        rows = settled.prep.task.rest.sections.evaluate(arm,props,path,protocol)
        if rows[-1]["load"]!=chosen["static"] or rows[-1]["stock_sha256"]!=prior.source.bc._digest(chosen["stock"]):
            raise ValueError("Selected pose mismatch")
        result["static_path"] = dict(rows=rows,summary=wall.waypoint.summarize(rows))
        reason = "static_preparation_rejected"
        if result["static_path"]["summary"]["sampled_pass"]:
            tcp = forward_kinematics(arm,target).tool_position().tolist()
            motion = settled.prep.run(arm,measure,folded,target,tcp,64,limits)
            result["motion"] = motion
            reason = "moving_preparation_rejected"
            if all(motion["checks"][k] for k in ("deadline","unclipped","travel","stock","stress_pa","displacement_m")):
                hold = settled.phase(arm,measure,motion["terminal"],None,tcp,limits,64)
                state = hold["terminal"]
                hold["terminal_joint_error_rad"] = float(max(abs(np.subtract(state["q_rad"],target))))
                hold["terminal_speed_rad_s"] = float(max(abs(np.array(state["qd_rad_s"]))))
                hold["checks"].update(terminal_joint=hold["terminal_joint_error_rad"]<=protocol["joint_endpoint_limit_rad"],
                                      terminal_speed=hold["terminal_speed_rad_s"]<=protocol["terminal_speed_limit_rad_s"])
                result["hold"] = hold
                result["released"] = all(v is True for v in hold["checks"].values())
                reason = None if result["released"] else "settled_handoff_rejected"
    result["block_reason"] = reason
    sites = settled.sequence(arm,measure,model,goals,state,result["released"],limits)
    result.update(sites=sites,sequence_pass=all(r["status"]=="passed" for r in sites))
    return result


def audit():
    pin = prior.source.pinned
    src = pin(settled.ARCHIVE,SHA)
    registry = pin(prior.source.EVALUATION,prior.source.EVAL_SHA)
    model = pin(prior.source.ARCHIVE,prior.SHA)["model"]
    morph = pin(wall.parent.ARCHIVE,wall.straight.SHA)
    commission = pin(settled.prep.task.rest.ARCHIVE,settled.prep.task.SHA)
    prior.source.bc.verify(registry)
    task, = [t for t in prior.source.bc.tasks("held_out") if t["xyz_m"][0]==ORIGIN]
    if (src["task"]==task or src["task"]!=morph["task"] or src["adapted_sha256"]!=prior.source.bc._digest(model)
        or src["limits"]!=prior.LIMITS or (src["payload_kg"],src["control_hz"],src["plant_hz"],src["kp"],src["kd"])!=(.125,32,256,36,12)):
        raise ValueError("Incompatible protocol or registered task")
    cases = {}
    control = {}
    for name,delta in (("short",-.02),("nominal",0.)):
        original = prior.source.bc._changed_forearm_length(prior.source.bc.build_arm(),delta)
        record, = [r for r in registry["rows"] if r["task"]==task and r["forearm_change_m"]==delta]
        if record["design_sha256"]!=prior.source.bc._digest(original.model_dump(mode="json")):
            raise ValueError("Unregistered donor")
        arm = wall.section_arm(original,(40,80,3.5))
        start = commission["cases"][name]["options"]["40x80x3.5/folded"]["start_rad"]
        if wall.properties(arm)["design_sha256"]!=src["cases"][name]["design_sha256"]:
            raise ValueError("Changed physical model")
        cases[name] = evaluate(arm,task,morph["cases"][name]["starts"],start,model,src)
        cases[name].update(folded_start_rad=start,donor_design_sha256=record["design_sha256"])
        control[name] = dict(case_sha256=prior.source.bc._digest(src["cases"][name]),
                             sequence_pass=src["cases"][name]["sequence_pass"])
    return dict(schema="daedalus.arch_settled_origin_transfer.v1",sources={settled.ARCHIVE.name:SHA,
                prior.source.EVALUATION.name:prior.source.EVAL_SHA,prior.source.ARCHIVE.name:prior.SHA,
                wall.parent.ARCHIVE.name:wall.straight.SHA,settled.prep.task.rest.ARCHIVE.name:settled.prep.task.SHA},
                task=task,original_task=src["task"],original_control=control,cases=cases,
                **{k:src[k] for k in ("limits","adapted_sha256","joint_endpoint_limit_rad","terminal_speed_limit_rad_s",
                                      "control_hz","plant_hz","kp","kd","payload_kg")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
