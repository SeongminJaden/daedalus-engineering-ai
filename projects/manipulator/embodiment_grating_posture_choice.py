"""Endpoint-only posture choice for the frozen loaded grating-holder request."""
import math
from core.assembly import forward_kinematics
from . import embodiment_grating_gravity_attribution as prior
from . import embodiment_arch_abstention_postures as roster

io, source = prior.io,prior.source
GRAVITY = ("embodiment-grating-gravity-attribution-v1.json","8263568a481ee631999f4d4bd30807794e659da621ac0858fbe6c667debb970b")


def choose(rows):
    passing = [r for r in rows if r["status"]=="static_pass"]
    return min(passing,key=lambda r:r["joint_change_rad"])["seed_name"] if passing else None


def audit():
    parent,diagnosis = (io.pinned(ref) for ref in (prior.ARCHIVE,GRAVITY))
    _,p,starts,_,_ = source.prepare()
    target = parent["target"]
    if io.digest(p)!=target["protocol_sha256"] or diagnosis["protocol_sha256"]!=target["protocol_sha256"]:
        raise ValueError("Different grating fixture")
    rows = []
    for start,old,diagnostic in zip(starts,target["rows"],diagnosis["rows"],strict=True):
        arm,_,state,ident = start
        q0 = state["q_rad"]
        witness, = old["executions"].values()
        original = witness["ik"]
        command = witness["action"]["command_m"]
        if (diagnostic["ik_sha256"] != io.digest(original) or diagnostic["stationary_endpoint_eligible"]
                or old["start"] != dict(identity=ident,release_sha256=io.digest(state)) or diagnostic["start"] != old["start"]
                or witness["status"] != "forecast_withheld"):
            raise ValueError("Wrong original posture or release")
        beam = source.strip.cap.timing.parent.gate.prior.rotor.loaded.replay.SCHEDULE.parent.beam.beam
        props = beam.section(arm)
        elbow, = (i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
        measure = prior.gravity.source.stock_evaluator(arm)
        attempts = []
        for name,seed in [("carried",q0),*roster.seeds(q0)]:
            r = dict(seed_name=name,seed_rad=seed,status="seed_outside_travel",ik=None,loads=None,pairs=None)
            attempts.append(r)
            if not arm.within_limits(seed,tol=0):
                continue
            ik = source.relay.sim.source.radial.bc.solve_position(arm,command,seed,original["position_tolerance_m"],
                                                                  original["output_limits_nm"],original["iterations_per_seed"],2700.)
            if name=="carried" and ik!=original:
                raise ValueError("Original IK was not reproduced")
            r.update(ik=ik,status="ik_failed")
            if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
                continue
            q = ik["retarget_q_rad"]
            hold = prior.gravity.static_at(arm,props,elbow,q,p["payload_kg"])
            if name=="carried" and any(not math.isclose(hold[k],diagnostic["controls"]["loaded"]["stationary_knots"][-1][k],
                                       rel_tol=1e-9,abs_tol=1e-12) for k in diagnosis["limits"]):
                raise ValueError("Original static loads differ")
            fk = forward_kinematics(arm,q).tool_position()
            error = math.dist(fk,p["selected_goal_m"])
            pairs = measure(dict(tick=0,q_rad=q))["pairs"]
            if len(pairs)!=10:
                raise ValueError("Incomplete stock evaluation")
            checks = dict(position=error<=original["position_tolerance_m"],travel=bool(arm.within_limits(q,tol=0)),
                          stock=all(pair["status"]=="positive_gap" for pair in pairs),
                          **{k:hold[k]<=v for k,v in diagnosis["limits"].items()})
            r.update(world_tcp_m=fk.tolist(),goal_error_m=error,joint_change_rad=math.dist(q,q0),pairs=pairs,checks=checks,
                     loads=hold,status="static_pass" if all(checks.values()) else "static_failed")
        rows.append(dict(start=old["start"],issued_command_m=command,original_ik_sha256=io.digest(original),
                         attempts=attempts,selected=choose(attempts),connection=None,physical_motion_passed=None))
    return dict(schema="daedalus.grating_posture_choice.v1",sources=dict((prior.ARCHIVE,GRAVITY)),goal_m=p["selected_goal_m"],
                payload_kg=p["payload_kg"],limits=diagnosis["limits"],policy_sha256=p["models"][1],rows=rows,
                scope="Position-only seeded IK from the achieved start. Minimum Euclidean joint change among static "
                      "endpoint passes, roster order breaks ties. Orientation is unconstrained. No transition, contact or hardware evaluation.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
