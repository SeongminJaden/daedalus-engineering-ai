"""Exact sampled signed torque inequalities for a variable TCP point mass at fixed motion."""
import json
import math
import numpy as np
from . import embodiment_ak70_task_torque_terms as terms

SOURCE = ("embodiment-ak70-task-torque-terms-v1.json",
          "2b3e0a73f629edebda55bdd4a74bb07e2025de29ad90d2fcbad97324886ff82b")
LOADS_KG = (.09, .10, .11)
CAPS_NM = (3.70, 3.69)


def interval(rows, cap):
    if not math.isfinite(cap) or cap <= 0 or not rows:
        raise ValueError("Expected nonempty signed constraints and positive cap")
    low, high = 0., math.inf
    lower = upper = None
    for row in rows:
        a,b = row["zero_nm"],row["slope_nm_per_kg"]
        if not all(map(math.isfinite,(a,b))):
            raise ValueError("Nonfinite torque equation")
        if b == 0:
            if abs(a) > cap:
                return dict(feasible=False, constant_violation=row)
            continue
        x,y = sorted(((-cap-a)/b,(cap-a)/b))
        if x > low:
            low, lower = x, row
        if y < high:
            high, upper = y, row
    return dict(feasible=low<=high, min_kg=low, max_kg=high if math.isfinite(high) else None,
                lower_witness=lower, upper_witness=upper)


def equations(doc,arm,release,task,expected):
    enc = terms.choice.sections.pair.drain.enc
    plant = enc.route.drain.loaded.timed.prior.mass_plant
    terms.choice.panel.verify_trace(doc["run"], release)
    if doc["run"]["trace_sha256"] != expected["trace_sha256"]:
        raise ValueError("Changed trajectory")
    knots = [release["reference_q_rad"], doc["ik"]["retarget_q_rad"]]
    joints = [j.name for j in arm.actuated_joints()]
    rotor = doc["plan"]["design"]["inertia_kg_m2"]
    shoulder = joints.index("j2_shoulder")
    rows, error = [], 0.
    for r in doc["run"]["trace"][:-1]:
        q,v = np.array(r["q_rad"]),np.array(r["qd_rad_s"])
        ref,speed,acc = plant.loaded.reference(knots, [64], r["tick"])
        if not np.array_equal(ref,r["reference_q_rad"]):
            raise ValueError("Changed joint reference")
        accel = acc + 36*(ref-q) + 12*(speed-v)
        m,g,c = terms.payload_terms(arm,q,v,1.)
        slopes = m @ accel + g + c
        baseline = np.array(r["command"]["requested_nm"])
        zero = baseline - .100*slopes
        direct = plant.loaded.payload.torque(arm,q,v,accel,.110)
        direct = plant.payload.controller.compensate(direct,accel,shoulder,rotor)
        difference = terms.verify_request({"affine":zero+.110*slopes},direct)
        error = max(error,difference)
        rows.extend(dict(task=task,tick=r["tick"],joint=joint,zero_nm=float(a),slope_nm_per_kg=float(b))
                    for joint,a,b in zip(joints,zero,slopes,strict=True))
    if len(rows)!=384:
        raise ValueError("Incomplete motion")
    return rows,error


def report(root=terms.fmt.ROOT):
    prior = terms.fmt.read(root,*SOURCE)
    docs = [terms.fmt.read(root,*terms.choice.panel.PINS[k]) for k in ("ak70","drain")]
    source = terms.choice.sections.pair.drain
    release = source.release(docs[0])
    geo = source.enc.cam.seq.prior.static.dowel.sim.source.transfer.wall
    bc = source.enc.cam.seq.prior.static.dowel.sim.source.radial.bc
    p = docs[0]["plan"]
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),p["section_mm"])
    if (geo.properties(arm)!=docs[0]["properties"] or prior["load_kg"]!=p["payload_kg"] or p["payload_kg"]!=.1
            or docs[1]["start"]!=release or p["design"]!=prior["design"] or prior["cap_nm"]!=CAPS_NM[0]):
        raise ValueError("Mismatched nominal design, release or limits")
    scenarios, all_rows, errors = {}, [], []
    for task,doc in zip(("encoder","drain"),docs,strict=True):
        rows,error = equations(doc,arm,release,task,prior["tasks"][task])
        all_rows.extend(rows)
        errors.append(error)
        scenarios[task] = [interval(rows,c) for c in CAPS_NM]
    peaks = {str(m): max(abs(row["zero_nm"]+m*row["slope_nm_per_kg"]) for row in all_rows) for m in LOADS_KG}
    return dict(schema="daedalus.ak70_payload_envelope.v1",sources=dict((SOURCE,*[
                terms.choice.panel.PINS[k] for k in ("ak70","drain")])), design=p["design"],
                cap_order_nm=CAPS_NM, per_task_intervals=scenarios, joint_intervals=[interval(all_rows,c) for c in CAPS_NM],
                peak_nm_by_load_kg=peaks, direct_110g_max_residual_nm=max(errors),
                trace_hashes={k:v["trace_sha256"] for k,v in prior["tasks"].items()},
                scope="Ideal known TCP point mass on two fixed 100 g trajectories, all sampled requested torques. "
                      "Changed-load commissioning, tracking, stress, thermal duty and hardware capacity unassessed.")


if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
