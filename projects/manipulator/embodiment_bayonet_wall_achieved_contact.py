"""Paired six-joint force-control trials from the 4 mm arm's achieved contact-posture hold."""
import json
import numpy as np

from . import embodiment_bayonet_wall_posture_handoff as handoff
from . import embodiment_bayonet_wall_contact as contact

SHA = "19b80d1d2549fde8c755ae8849ed8dcbc84b770ab8638dfa3a1524ec9b3753bc"
ARCHIVE = handoff.ARCHIVE.with_name("embodiment-bayonet-wall-achieved-contact-v1.json")
source = handoff.source


def state_from(data):
    if data["status"] != "released":
        return None
    state = handoff.transfer.choice.parent.prefix.state
    last = data["start"]
    for phase,ticks in ((data["movement"],64),(data["hold"],16)):
        r = phase["run"]
        gates = r["checks"] if ticks==16 else handoff.transfer.commission.MOTION_GATES
        if (not phase["fixture"]["clear"] or not all(r["checks"][k] for k in gates)
                or r["trace_sha256"]!=source.digest(r["trace"]) or r["trace"][-1]["tick"]!=ticks
                or state(r["trace"][0])!=last):
            raise ValueError("Invalid achieved posture phase")
        last = state(r["trace"][-1])
    if last!=data["handoff"]["state"] or not data["handoff"]["force"]["nominal_pass"]:
        raise ValueError("Invalid posture handoff")
    return last


def audit():
    pin = source.radial.previous.pinned
    prior = pin(handoff.ARCHIVE,SHA)
    ctrl = handoff.transfer.choice.parent
    protocol = pin(ctrl.control.ARCHIVE,ctrl.CONTROL_SHA)
    witness = pin(ctrl.ARCHIVE,handoff.transfer.choice.governor.SHA)
    state = state_from(prior)
    report = dict(schema="daedalus.bayonet_wall_achieved_contact.v1",handoff_sha256=SHA,
                  protocol_sha256=ctrl.CONTROL_SHA,witness_sha256=handoff.transfer.choice.governor.SHA,
                  identity=prior["identity"],task_sha256=prior["task_sha256"],limits=prior["limits"],
                  status="blocked_handoff",cases={},start_s=10.,control_hz=1000,plant_hz=2000)
    if state is None:
        return report
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,4.))
    props = source.transfer.wall.properties(arm)
    if (props["design_sha256"]!=prior["identity"]["arm_sha256"] or protocol["payload_kg"]!=contact.rotor.loaded.MASS
            or protocol["control_hz"]!=1000 or witness["task_sha256"]!=prior["task_sha256"]
            or witness["goal_plane_point_m"]!=prior["plane_m"] or witness["inward_normal"]!=prior["normal"]):
        raise ValueError("Fixture, payload, assembly, clock or task mismatch")
    case = dict(state=state,normal_world=prior["normal"],plane_m=prior["plane_m"],cap_nm=prior["limits"]["torque_cap_nm"])
    measure = handoff.transfer.commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    report.update(status="evaluated",state_sha256=source.digest(state),hold_trace_sha256=prior["hold"]["run"]["trace_sha256"],
                  plane_m=prior["plane_m"],normal_world=prior["normal"])
    for label in ("nominal","overload"):
        request = witness["cases"][prior["identity"]["drive"]]["contact"]["conditions"][label]["request_n"]
        ceiling = min(request,protocol["reference_limit_fraction"]*protocol["contact_limit_n"])
        run = contact.timegrid.replay(arm,case,prior["identity"],protocol,ceiling,2)
        trace = run["trace"]
        if (trace[0]["q_rad"]!=state["q_rad"] or trace[0]["qd_rad_s"]!=state["qd_rad_s"]
                or trace[0]["depth_m"]!=prior["hold"]["fixture"]["depth_m"][-1]
                or trace[0]["command"]["interval_n"]!=prior["handoff"]["force"]["interval"]["bounds_n"]):
            raise ValueError("Discontinuous release or signed thrust interval")
        # The inherited overload replay scores raw_pass at 2 N. Score each actual request.
        run["raw_pass"] = (len(trace)==301 and run["status"]=="completed" and not run["tripped"]
                           and run["peak_sampled_force_n"]<=protocol["contact_limit_n"]
                           and all(abs(r["force_n"]-request)<=protocol["tracking_tolerance_n"] for r in trace[-51:]))
        loads = contact.assess_structure(arm,prior["identity"],run,np.asarray(prior["normal"]),props)
        cad = [measure(trace[t]) for t in (0,75,150,225,300) if t<len(trace)]
        stress = max((r["stress_pa"] for r in loads),default=None)
        disp = max((r["tip_displacement_m"] for r in loads),default=None)
        report["cases"][label]=dict(request_n=request,ceiling_n=ceiling,run=run,stress_pa=stress,displacement_m=disp,
                                    beam_samples=len(loads),beam_sha256=source.digest(loads),cad=cad,
                                    decision=contact.decision(run,stress,disp,cad,prior["limits"]))
    return report


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
