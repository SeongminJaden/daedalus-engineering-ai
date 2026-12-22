"""Bounded uniform duration search on four frozen development panel references."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_cartesian_retime_feedback as base

SOURCE = ("embodiment-cartesian-retime-feedback-v1.json",
          "13c52266a4b0e89711c2b9d3dcbbb0ada7d9a0d5308220c2d20a482ed2bb4cf6")
SCALES = (2., 4.)


def outcome(scale, duration, runs):
    worst = [max(s["error_m"] for s in r["sites"][1:]) if r["failure"] is None else None for r in runs]
    return dict(scale=scale, segment_s=duration, runs=runs, worst_post_start_errors_m=worst,
                both_rates_pass=all(r["passes_all"] for r in runs))


def search(baseline, evaluate):
    trials = [baseline]
    bracket = None
    for scale in SCALES:
        trial = evaluate(scale)
        trials.append(trial)
        if trial["both_rates_pass"]:
            bracket = [trials[-2]["scale"], scale]
            # At least three observations, both errors decreasing in each rate's worst deadline.
            if len(trials)>=3 and all(
                x is not None and y is not None and y<=x
                for a,b in zip(trials,trials[1:]) for x,y in zip(a["worst_post_start_errors_m"],b["worst_post_start_errors_m"])
            ):
                mid = sum(bracket)/2
                probe = evaluate(mid)
                trials.append(probe)
                bracket[int(probe["both_rates_pass"])] = mid
            break
    return dict(trials=trials, sampled_fail_pass_scale_pair=bracket,
                status="sampled_fail_pass_pair" if bracket else "no_joint_rate_pass_at_tested_scales")


def run_case(c, route):
    bc = base.retime.policy.learned.bc
    policy = route["policies"][c["policy"]]
    arm = bc._changed_forearm_length(bc.build_arm(),c["forearm_delta_m"])
    if bc._digest(arm.model_dump(mode="json"))!=c["design_sha256"] or bc._digest(policy)!=c["reference_sha256"]:
        raise ValueError("Changed design or policy reference")
    def at(scale):
        dt = c["segment_s"]*scale
        return outcome(scale,dt,[base.replay(arm,policy,dt,hz) for hz in (400,800)])
    if any(r["passes_all"] for r in c["runs"]):
        raise ValueError("Expected a failed baseline at each rate")
    return {**{k:v for k,v in c.items() if k!="runs"}, **search(outcome(1.,c["segment_s"],c["runs"]),at)}


def study():
    load = base.retime.policy.segments.load
    original = load(*SOURCE)
    routes = load(*base.retime.SOURCE)
    if (original["route_sha256"]!=base.retime.SOURCE[1] or original["control_hz"]!=base.CONTROL_HZ
            or (original["kp"],original["kd"])!=(base.fb.KP,base.fb.KD)):
        raise ValueError("Changed source, controller cadence or gains")
    lookup = {r["record_id"]:r for r in routes["records"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run_case,original["cases"],[lookup[c["record_id"]] for c in original["cases"]]))
    return dict(schema="daedalus.cartesian_feedback_slowing.v1",source_sha256=SOURCE[1],
                route_sha256=original["route_sha256"],kp=original["kp"],kd=original["kd"],
                control_hz=original["control_hz"],split=original["split"],ceiling_scale=SCALES[-1],cases=results,
                scope="One synthetic panel route, zero payload, unchanged sampled-data control and exact deadlines. "
                      "Double duration to at most four times baseline; one midpoint only after three monotone observed "
                      "worst errors at both rates. Sampled fail/pass pairs do not establish a global threshold. "
                      "No collision, thermal, actuator-bandwidth or hardware assessment.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
