"""Prospective inclined-plane transfer of the sealed development contact-design rule."""
import json
import math

import numpy as np
from core.assembly.kinematics import position_jacobian
from core.assembly.statics import gravity_vector, joint_torques
from . import embodiment_cable_guide_wall_selection as selector
from . import embodiment_bayonet_repostured_touch as thin_release

choice = selector.choice
achieved, source = choice.achieved, choice.source
SHA = "1e56a4ac03c7466853be2dc0eaadb5f91a41abeae4fdd6ab22eb1d0886ddf61c"
ARCHIVE = selector.ARCHIVE.with_name("embodiment-inclined-datum-contact-v1.json")
SPEC = dict(family="inclined_inspection_face",split="prospective_conditional_fixture_transfer",
            task_class="nominal_contact",point_m=[.457,.183,.026],tilt_from_y_toward_z_deg=15.,
            request_n=.75,control_ticks=300,control_hz=1000,plant_hz=2000)


def audit():
    pin = source.radial.previous.pinned
    prior=pin(selector.ARCHIVE,SHA)
    development=pin(choice.ARCHIVE,selector.parent.SHA)
    bracket=pin(selector.parent.ARCHIVE,selector.SHA)
    rule=selector.fit_rule(development,bracket)
    if rule!=prior["rule"] or prior["selection_sha256"]!=source.digest([rule,prior["spec"],prior["selected_wall"]]):
        raise ValueError("Frozen task-class rule mismatch")
    selected=rule["picks"].get(SPEC["task_class"])
    seal=source.digest([rule,SPEC,selected])
    thin=pin(thin_release.transition.ARCHIVE,thin_release.SHA)
    thick=pin(achieved.handoff.ARCHIVE,achieved.SHA)
    guide=achieved.handoff.transfer.choice.parent
    protocol=pin(guide.control.ARCHIVE,guide.CONTROL_SHA)
    if (thin["limits"]!=thick["limits"] or thick["limits"]!=development["limits"] or thick["plane_m"]!=SPEC["point_m"]
            or thick["normal"]!=[0,1,0] or protocol["control_hz"]!=SPEC["control_hz"]):
        raise ValueError("Inconsistent parent plane or limits")
    angle=math.radians(SPEC["tilt_from_y_toward_z_deg"])
    normal=np.array([0.,math.cos(angle),math.sin(angle)])
    plane=np.array(SPEC["point_m"])
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    cases={}
    for wall,prefix,state in (("3.5",thin,thin_release.release(thin)),("4.0",thick,achieved.state_from(thick))):
        arm=source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        props=source.transfer.wall.properties(arm)
        identity=prefix["identity"]
        if props["design_sha256"]!=identity["arm_sha256"] or identity["arm_sha256"]!=development["designs"][wall]["design_sha256"]:
            raise ValueError("Invalid assembly")
        result=dict(status="blocked_prior_release",identity=identity,state_sha256=None,phase_checks={},interval=None,run=None,metrics=None)
        cases[wall]=result
        if state is None:
            continue
        result["state_sha256"]=source.digest(state)
        if result["state_sha256"]!=development["designs"][wall]["state_sha256"]:
            raise ValueError("Contact release mismatch")
        for name in ("movement","hold"):
            run=prefix[name]["run"]
            screen=thin_release.transition.plane_screen(arm,run["trace"],plane,normal)
            result["phase_checks"][name]=dict(trace_sha256=run["trace_sha256"],**screen)
        if not all(v["clear"] for v in result["phase_checks"].values()):
            result["status"]="blocked_sampled_plane_crossing"
            continue
        q=state["q_rad"]
        gravity=joint_torques(arm,q,2700.,protocol["payload_kg"]*gravity_vector())
        slopes=normal@position_jacobian(arm,q)
        interval=thin_release.governor.thrust_interval(gravity.tolist(),slopes.tolist(),prefix["limits"]["torque_cap_nm"],protocol["command_limit_n"])
        result["interval"]=interval
        if interval["status"]!="available" or interval["bounds_n"][1]<SPEC["request_n"]:
            result["status"]="blocked_static_thrust"
            continue
        case=dict(state=state,normal_world=normal.tolist(),plane_m=plane.tolist(),cap_nm=prefix["limits"]["torque_cap_nm"])
        req=SPEC["request_n"]
        run=choice.contact.timegrid.replay(arm,case,identity,protocol,req,2)
        trace=run["trace"]
        if (trace[0]["q_rad"]!=state["q_rad"] or trace[0]["qd_rad_s"]!=state["qd_rad_s"]
                or trace[0]["depth_m"]!=result["phase_checks"]["hold"]["depth_m"][-1]):
            raise ValueError("Discontinuous contact state")
        loads=choice.contact.assess_structure(arm,identity,run,normal,props)
        measure=thin_release.transition.commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        cad=[measure(trace[t]) for t in (0,75,150,225,300) if t<len(trace)]
        metrics=choice.record(run,req,req,max(x["stress_pa"] for x in loads),max(x["tip_displacement_m"] for x in loads),
                              cad,protocol,prefix["limits"])
        run["raw_pass"]=metrics["raw_force_pass"]
        result.update(status="passed" if metrics["raw_eligible"] else "failed",run=run,metrics=metrics,
                      beam_sha256=source.digest(loads),cad=cad)
    return dict(schema="daedalus.inclined_datum_contact.v1",spec=SPEC,rule_sha256=source.digest(rule),seal_sha256=seal,
                sources=[SHA,selector.parent.SHA,selector.SHA,thin_release.SHA,achieved.SHA,guide.CONTROL_SHA],
                normal=normal.tolist(),selected_wall=selected,cases=cases,selected_status=cases[selected]["status"] if selected else "unassessed")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
