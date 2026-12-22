"""Exploratory shelf retiming with sampled inverse dynamics and frozen feedback."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
from physics.dynamics.equations import inverse_dynamics

from . import embodiment_cartesian_shelf_feedback as shelf

base = shelf.base
SOURCE = ("embodiment-cartesian-shelf-feedback-v1.json",
          "a41e45e7360760c555a3ac697e206142fc7125abd833ff4d1c39aa5c01df6a14")
MULTIPLIERS = (2, 3, 4)


def sample_torque(arm, trial, seconds, protocol):
    """Evaluate both knot sides independently on the parent's normalized grid."""
    samples = []
    rows = trial["rows"]
    for i, (a, b) in enumerate(zip(rows, rows[1:])):
        start, end = (np.array(r["retained_q_rad"]) for r in (a,b))
        for k in range(base.retime.INTERVALS + 1):
            q,v,acc = base.retime.policy.segments.quintic(start,end,k/base.retime.INTERVALS,seconds)
            torque = inverse_dynamics(arm,q,v,acc,protocol["density_kg_m3"])
            samples.append(dict(segment=i, sample=k, signed_torque_nm=torque.tolist()))
    peak = max(abs(t) for s in samples for t in s["signed_torque_nm"])
    return dict(samples=samples, peak_abs_nm=peak,
                within_limits=all(abs(t)<=limit for s in samples
                                  for t,limit in zip(s["signed_torque_nm"],protocol["limits_nm"],strict=True)))


def evaluate(case, route, protocol):
    trial = route["policies"][case["policy"]]
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    if (bc._digest(trial) != case["reference_sha256"] or bc._digest(arm.model_dump(mode="json")) != case["design_sha256"]
        or case["split"] != "held_out" or case["task_id"] != shelf.SHELF_ID):
        raise ValueError("Changed shelf reference, design or split")
    result = {k:v for k,v in case.items() if k not in ("segment_s","runs")}
    trials = []
    for scale in MULTIPLIERS:
        record = dict(multiplier=scale, segment_s=None, prescribed=None, runs=None)
        if case["runs"] is not None:
            dt = scale*case["retiming"]["minimum_common_segment_s"]
            prescribed = sample_torque(arm,trial,dt,protocol)
            runs = []
            for baseline in case["runs"]:
                if scale == 2:
                    if dt != case["segment_s"]:
                        raise ValueError("Changed duration control")
                    run = baseline["position_targeted"]
                else:
                    run = base.replay(arm,trial,dt,baseline["plant_hz"],
                                      hold_acceleration=shelf.position.position_acceleration)
                runs.append(run)
            record.update(segment_s=dt,prescribed=prescribed,runs=runs)
        trials.append(record)
    return dict(**result,trials=trials)


def study():
    load = base.retime.policy.segments.load
    parent = load(*SOURCE)
    if (parent["sources"][base.retime.SOURCE[0]] != base.retime.SOURCE[1] or
        (parent["control_hz"], parent["phase"], parent["kp"], parent["kd"]) != (base.CONTROL_HZ,0,base.fb.KP,base.fb.KD)):
        raise ValueError("Changed source protocol")
    frozen = load(*base.retime.SOURCE)
    routes = {r["record_id"]:r for r in frozen["records"]}
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases = list(pool.map(evaluate,parent["cases"],[routes[c["record_id"]] for c in parent["cases"]],
                              [frozen["protocol"]]*len(parent["cases"])))
    return dict(schema="daedalus.cartesian_shelf_slowing.v1", sources={**parent["sources"],SOURCE[0]:SOURCE[1]},
                task_id=parent["task_id"], split=parent["split"], checkpoint_sha256=parent["checkpoint_sha256"],
                teacher_sha256=parent["teacher_sha256"], control_hz=parent["control_hz"], kp=parent["kp"],kd=parent["kd"],
                phase=0, multipliers=list(MULTIPLIERS), cases=cases,
                scope="Exploratory reuse after the shelf 2x result. Unloaded prescribed inverse dynamics on 21 sites per segment; "
                      "exact physical deadlines in zero-phase closed-loop feedback. No between-sample torque or hardware guarantee.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
