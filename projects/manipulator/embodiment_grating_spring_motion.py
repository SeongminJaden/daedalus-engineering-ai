"""Fixed-reference inverse dynamics with and without the registered ideal spring."""
import math
import numpy as np
from . import embodiment_grating_deep_section as deep
from . import embodiment_grating_counterbalance as spring

io, source = deep.io,deep.source
SPRING = ("embodiment-grating-counterbalance-v1.json","077a5443f6b8f4f39729b632a0ef85b2029f2734d57623c983145705a36d2003")


def assisted_torque(torque,index,assist):
    result = np.array(torque,dtype=float,copy=True)
    result[index] -= assist
    return result


def audit():
    mechanism,section,grating = map(io.pinned,(SPRING,spring.drive.SOURCE,deep.prior.ARCHIVE))
    _,p,starts,_,_ = source.prepare()
    if (mechanism["formula_inputs"]!=spring.SPRING or io.digest(p)!=grating["target"]["protocol_sha256"]
            or not mechanism["all_hold_torque_pass"] or p["ticks"]!=64 or p["rates_hz"]!=[32,256]):
        raise ValueError("Different candidate, motion or stationary gate")
    geo = source.relay.sim.source.transfer.wall
    rotor = source.strip.cap.timing.parent.gate.prior.rotor
    beam = rotor.loaded.replay.SCHEDULE.parent.beam.beam
    cases = []
    for start,c,old in zip(starts,section["cases"],grating["target"]["rows"],strict=True):
        arm,_,state,ident = start
        candidate = geo.section_arm(arm,section["section_mm"])
        props = geo.properties(candidate)
        w, = old["executions"].values()
        end = w["ik"]["retarget_q_rad"]
        if (props!=c["candidate_props"] or c["donor"]!=dict(identity=ident,release_sha256=io.digest(state))
                or mechanism["candidate"]!=c["candidate"] or c["poses"]["end"]["q_rad"]!=end
                or c["issued_command_m"]!=w["action"]["command_m"]):
            raise ValueError("Different trajectory or structural assembly")
        shoulder, = (i for i,j in enumerate(candidate.actuated_joints()) if j.name=="j2_shoulder")
        elbow, = (i for i,j in enumerate(candidate.actuated_joints()) if j.child=="forearm")
        stock = deep.prior.gravity.source.stock_evaluator(candidate)
        samples = []
        for tick in range(65):
            q,v,a = rotor.loaded.reference([state["reference_q_rad"],end],[64],tick)
            rigid = rotor.loaded.payload.torque(candidate,q,v,a,p["payload_kg"])
            torque = rotor.controller.compensate(rigid,a,shoulder,c["candidate"]["inertia_kg_m2"])
            b = beam.response(candidate,props["beam"],(q,v,a),p["payload_kg"],rigid,elbow)
            spring_row = spring.at_angle(q[shoulder],spring.SPRING)
            torques = assisted_torque(torque,shoulder,spring_row["assist_nm"])
            pairs = stock(dict(tick=tick,q_rad=q.tolist()))["pairs"] if tick%8==0 else None
            if pairs is not None and len(pairs)!=10:
                raise ValueError("Incomplete stock pair set")
            samples.append(dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),qdd_rad_s2=a.tolist(),
                                raw_nm=torque.tolist(),assisted_nm=torques.tolist(),spring=spring_row,stock_pairs=pairs,
                                travel=bool(candidate.within_limits(q,tol=0)),stress_pa=b["peak_stress_pa"],
                                displacement_m=b["tip_displacement_m"]))
        terminal, = (h for h in mechanism["holds"] if h["donor"]==c["donor"] and h["stage"]=="end")
        if not math.isclose(samples[-1]["assisted_nm"][shoulder],terminal["residual_shoulder_nm"],abs_tol=1e-10,rel_tol=0):
            raise ValueError("Stationary endpoint parity failed")
        peak = {}
        for key in ("raw_nm","assisted_nm"):
            value,tick,joint = max((abs(t),s["tick"],j) for s in samples for j,t in enumerate(s[key]))
            peak[key] = dict(value_nm=value,tick=tick,joint_index=joint,margin_nm=p["caps"]["requested_torque_nm"]-value)
        points = [spring.SPRING["anchor_xy_m"],*(s["spring"]["lug_xy_m"] for s in samples)]
        rad = mechanism["properties"]["outer_diameter_m"]/2
        box = [[min(v[i] for v in points)-rad,max(v[i] for v in points)+rad] for i in (0,1)]+[[-rad,rad]]
        gap = min(pair["distance_mm"] for s in samples for pair in (s["stock_pairs"] or []))
        gates = dict(assisted_torque=peak["assisted_nm"]["margin_nm"]>=0,
                     beam_stress=max(s["stress_pa"] for s in samples)<=p["caps"]["stress_pa"],
                     beam_displacement=max(s["displacement_m"] for s in samples)<=p["limits"]["displacement_limit_m"],
                     travel=all(s["travel"] for s in samples),stock_at_nine_knots=all(pair["status"]=="positive_gap"
                         for s in samples for pair in (s["stock_pairs"] or [])))
        cases.append(dict(donor=c["donor"],reference_start=state["reference_q_rad"],reference_end=end,samples=samples,
                          peak=peak,gates=gates,modeled_pass=all(gates.values()),minimum_sampled_stock_mm=gap,
                          spring_local_box_m=box,actual_tracking=None))
    return dict(schema="daedalus.grating_spring_motion.v1",sources=dict((SPRING,spring.drive.SOURCE,deep.prior.ARCHIVE)),
                candidate=mechanism["candidate"],payload_kg=p["payload_kg"],task_goal_m=p["selected_goal_m"],cases=cases,
                scope="Prescribed reference inverse dynamics, massless ideal spring acting solely at shoulder, rotor included. "
                      "Two donor configurations of one candidate design. Forearm beam uses distal rigid-body loads; spring "
                      "mount and bearing loads unassessed. CAD samples omit spring hardware. Local tube envelope is descriptive. "
                      "No achieved redesign trajectory, installed clearance, feedback behavior, tracking or hardware validation.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
