"""Reference-only endpoint-position feedforward at frozen development panel deadlines."""
import json
from concurrent.futures import ProcessPoolExecutor

from . import embodiment_cartesian_hold_feedforward as previous

base = previous.base
SOURCE = ("embodiment-cartesian-hold-feedforward-v1.json",
          "4ec4e1cd79e1a3e553868206b4936bb42abe8ef86d044f3114676b5591529b0f")


def position_acceleration(knots, dt, start, end, start_velocity):
    """Constant acceleration reproducing prescribed hold-end position from reference state."""
    def position(t):
        seg = min(int(t/dt),len(knots)-2)
        return base.retime.policy.segments.quintic(knots[seg],knots[seg+1],(t-seg*dt)/dt,dt)[0]
    h = end-start
    return 2*(position(end)-position(start)-h*start_velocity)/h**2


def evaluate(case,route):
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(),case["forearm_delta_m"])
    trial = route["policies"][case["policy"]]
    if bc._digest(arm.model_dump(mode="json"))!=case["design_sha256"] or bc._digest(trial)!=case["reference_sha256"]:
        raise ValueError("Changed arm or policy knots")
    pairs = []
    for ref in case["pairs"]:
        vel = ref["average_acceleration_run"]
        run = base.replay(arm,trial,case["segment_s"],vel["plant_hz"],hold_acceleration=position_acceleration)
        if run["sites"][0]!=vel["sites"][0] or (not run["failure"] and not vel["failure"] and
                [c["time_s"] for c in run["commands"]] != [c["time_s"] for c in vel["commands"]]):
            raise ValueError("Unmatched start or control updates")
        pairs.append(dict(instantaneous_run_sha256=ref["baseline_run_sha256"],instantaneous_sites=ref["baseline_sites"],
                          velocity_run_sha256=bc._digest(vel),velocity_sites=vel["sites"],position_run=run))
    return {**{k:v for k,v in case.items() if k!="pairs"},"pairs":pairs}


def study():
    load = base.retime.policy.segments.load
    old = load(*SOURCE)
    if old["route_sha256"]!=base.retime.SOURCE[1] or (old["control_hz"],old["kp"],old["kd"])!=(base.CONTROL_HZ,base.fb.KP,base.fb.KD):
        raise ValueError("Controller or source changed")
    routes = {r["record_id"]:r for r in load(*base.retime.SOURCE)["records"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(evaluate,old["cases"],[routes[c["record_id"]] for c in old["cases"]]))
    return dict(schema="daedalus.cartesian_position_feedforward.v1",prior_sha256=SOURCE[1],route_sha256=old["route_sha256"],
                split=old["split"],control_hz=old["control_hz"],kp=old["kp"],kd=old["kd"],cases=cases,
                scope="Position-equivalent acceleration from reference positions and initial reference velocity only. "
                      "One unloaded development route. Actual acceleration varies with plant state under held torque. "
                      "Finishing on time is scored at Cartesian waypoints. No collision or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
