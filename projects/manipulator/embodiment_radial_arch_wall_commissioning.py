"""Commission the short 4 mm arch arm from folded rest before querying its radial policy."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_radial_arch_wall_transfer as transfer

source = transfer.source
settled = source.settled
PRESCRIBED = "522ed7ca16cd9055bc0430a94b0cbc2a719e81e21464b9006fb478e65547ee48"
PATH = source.ARCHIVE.with_name("embodiment-radial-arch-wall-transfer-v1.json")
MOVEMENT_GATES = ("deadline","unclipped","travel","stock","stress_pa","displacement_m")


def audit():
    pin = source.radial.previous.pinned
    prior = pin(PATH,PRESCRIBED)
    prep = pin(settled.prep.ARCHIVE,settled.SHA)
    frozen = pin(source.radial.ARCHIVE,source.RADIAL_SHA)
    model = frozen["model"]
    target = prep["cases"]["short"]
    start,end,tcp = target["start_q_rad"],target["target_q_rad"],target["target_tcp_m"]
    arm = source.transfer.wall.section_arm(source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02),(40,80,4))
    props = source.transfer.wall.properties(arm)
    if (props!=prior["candidate_properties"] or target["design_sha256"]!=prior["baseline_properties"]["design_sha256"]
            or any(prior[k]!=prep[k] for k in ("task","limits","kp","kd","payload_kg","control_hz","plant_hz"))
            or source.digest(model)!=prior["model_sha256"] or forward_kinematics(arm,end).tool_position().tolist()!=tcp
            or source.digest(prior["handoff"])!=prior["handoff_sha256"] or prior["handoff"]["reference_q_rad"]!=end):
        raise ValueError("Incompatible design, target, handoff or controller")
    grid = [dict(index=i,q_rad=((1-i/16)*np.asarray(start)+(i/16)*np.asarray(end)).tolist()) for i in range(17)]
    samples = transfer.sections.evaluate(arm,props,grid,prep)
    measure = settled.physics.schedule.stock_evaluator(arm)
    motion=hold=handoff=None
    reason="static_preparation_failed"
    if all(all(v is True for v in row["checks"].values()) for row in samples):
        motion=settled.prep.run(arm,measure,start,end,tcp,64,prep["limits"])
        base, = [r for r in target["runs"] if r["ticks"]==64]
        if (motion["reference_sha256"]!=base["reference_sha256"] or
                any(motion["initial"][k]!=base["initial"][k] for k in transfer.STATE)):
            raise ValueError("Changed folded rest, velocity or preparation reference")
        reason="movement_failed"
        if all(motion["checks"][k] is True for k in MOVEMENT_GATES):
            hold=settled.phase(arm,measure,motion["terminal"],None,tcp,prep["limits"],64)
            last=hold["terminal"]
            hold["terminal_joint_error_rad"]=max(abs(q-r) for q,r in zip(last["q_rad"],end,strict=True))
            hold["terminal_speed_rad_s"]=max(map(abs,last["qd_rad_s"]))
            hold["checks"].update(terminal_joint=hold["terminal_joint_error_rad"]<=prep["joint_endpoint_limit_rad"],
                                  terminal_speed=hold["terminal_speed_rad_s"]<=prep["terminal_speed_limit_rad_s"])
            reason="hold_failed"
            if all(v is True for v in hold["checks"].values()):
                handoff=last
                reason=None
    goals=prep["task"]["xyz_m"][1:]
    if handoff is None:
        rows=[dict(site=i+1,goal_m=g,deadline_s=3+i/2,status="blocked",request=None,decision=None,ik=None,run=None)
              for i,g in enumerate(goals)]
    else:
        rows=source.execute(arm,measure,goals,handoff,prep["limits"],lambda tool,goal:source.radial.predict(model,tool,goal),
                            prior["model_sha256"])
        transfer.validate_chain(rows,handoff,goals)
        if rows[0]["request"]["tool_xyz"]!=forward_kinematics(arm,handoff["q_rad"]).tool_position().tolist():
            raise ValueError("First request differs from achieved handoff FK")
    return dict(schema="daedalus.radial_arch_wall_commissioning.v1",
                sources={PATH.name:PRESCRIBED,settled.prep.ARCHIVE.name:settled.SHA,source.radial.ARCHIVE.name:source.RADIAL_SHA},
                **{k:prior[k] for k in ("task","candidate_properties","model_sha256","train_content_sha256","limits",
                                         "control_hz","plant_hz","payload_kg","kp","kd")},
                initial_rest_rad=start,target_q_rad=end,target_tcp_m=tcp,static_samples=samples,movement=motion,hold=hold,
                hold_joint_limit_rad=prep["joint_endpoint_limit_rad"],hold_speed_limit_rad_s=prep["terminal_speed_limit_rad_s"],
                block_reason=reason,achieved_handoff=handoff,prescribed_comparator_sha256=prior["handoff_sha256"],
                prescribed_comparator_first_request=prior["candidate"][0]["request"],sites=rows,
                route_pass=reason is None and all(r["status"]=="passed" for r in rows),
                scope="One simulated commissioning and task from the documented folded rest on a reused origin")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
