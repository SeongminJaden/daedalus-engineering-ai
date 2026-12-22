"""Compare instantaneous and hold-average reference acceleration on frozen panel paths."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_cartesian_feedback_slowing as slowing

base = slowing.base
SOURCE = ("embodiment-cartesian-feedback-slowing-v1.json",
          "ac369c18296ae044dd5ea13d9e32d632cdcb3e3b05cc898a210be92465c55a76")


def average_acceleration(knots,dt,start,end,start_velocity):
    """Integrate prescribed acceleration through any interior rest-to-rest knot."""
    segment = min(int(end/dt),len(knots)-2)
    _, end_velocity, _ = base.retime.policy.segments.quintic(
        knots[segment],knots[segment+1],(end-segment*dt)/dt,dt)
    return (end_velocity-start_velocity)/(end-start)


def evaluate(case, route):
    control, = (t for t in case["trials"] if t["scale"]==2)
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    trial = route["policies"][case["policy"]]
    if bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"] or bc._digest(trial)!=case["reference_sha256"]:
        raise ValueError("Design or reference mismatch")
    pairs = []
    for original in control["runs"]:
        revised = base.replay(arm,trial,control["segment_s"],original["plant_hz"],hold_acceleration=average_acceleration)
        if revised["sites"][0]!=original["sites"][0] or (
            revised["failure"] is None and original["failure"] is None and
            [r["time_s"] for r in revised["commands"]] != [r["time_s"] for r in original["commands"]]
        ):
            raise ValueError("Initial condition or controller clock changed")
        pairs.append(dict(baseline_run_sha256=bc._digest(original),baseline_sites=original["sites"],
                          baseline_clipped=original["clipped_commands"],average_acceleration_run=revised))
    return {**{k:case[k] for k in ("design_sha256","policy","forearm_delta_m","task_id","record_id","reference_sha256")},
            "segment_s":control["segment_s"], "pairs":pairs}


def study():
    load = base.retime.policy.segments.load
    old = load(*SOURCE)
    routes = load(*base.retime.SOURCE)
    if old["route_sha256"]!=base.retime.SOURCE[1] or (old["kp"],old["kd"],old["control_hz"])!=(base.fb.KP,base.fb.KD,base.CONTROL_HZ):
        raise ValueError("Changed controller or policy path ancestry")
    lookup = {r["record_id"]:r for r in routes["records"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(evaluate,old["cases"],[lookup[c["record_id"]] for c in old["cases"]]))
    return dict(schema="daedalus.cartesian_hold_feedforward.v1",source_sha256=SOURCE[1],route_sha256=old["route_sha256"],
                split=old["split"],kp=old["kp"],kd=old["kd"],control_hz=old["control_hz"],cases=cases,
                scope="One unloaded development route, fixed 2x durations, identical gains/clock/torque caps. "
                      "Reference preview only. Mean reference acceleration does not guarantee mean realized joint "
                      "acceleration under held torque and state-dependent rigid dynamics. No hardware or collision claim.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
