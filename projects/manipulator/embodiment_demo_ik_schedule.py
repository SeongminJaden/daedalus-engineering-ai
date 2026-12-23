"""Compare independent and carried-seed position IK on the inspection demo's authored clock.

Each interval joins two accepted configurations linearly in the bounded joint coordinates.
The reported rates are exact for that interpolation and necessary average rates for these
particular joint endpoints. Entry at time zero is assumed. Cartesian motion between knots,
acceleration, collisions, feedback and motor performance are outside this screen.
"""
import hashlib
import json
import math
from pathlib import Path

from core.assembly import forward_kinematics
from . import embodiment_demo as demo

DATA = Path(__file__).resolve().parents[2] / "docs/physical_ai"
SOURCE = "embodiment-demo-development-v1.json"
CONTROL = "embodiment-demo-development-evaluation-v1.jsonl"
SOURCE_HASH = "0cbea2f36b1b6123055970db473605ea24af762bc9423aa1aab9ca5491ec0259"
CONTROL_HASH = "a69d9eeb8acbb9f69ff39338e2c6fae3c0168e703459c33386eb2bfe890c06cc"


def interval(previous, current, seconds, cap):
    if not all(math.isfinite(x) and x > 0 for x in (seconds, cap)):
        raise ValueError("Positive finite interval and speed cap required")
    rates = [(b-a)/seconds for a,b in zip(previous,current,strict=True)]
    peak = max(map(abs,rates))
    return dict(rate_rad_s=rates, peak_rad_s=peak, passes=peak <= cap)


def study():
    doc, source = demo.load_demo(DATA / SOURCE, "development")
    raw = (DATA / CONTROL).read_bytes()
    if (source != SOURCE_HASH or hashlib.sha256(raw).hexdigest() != CONTROL_HASH
            or "kinematic_rollout" not in doc["permitted_use"]):
        raise ValueError("Unverified source or missing rollout permission")
    group = demo._digest([doc["frame"],doc["units"],doc["samples"]])
    controls = {(r["forearm_change_m"],r["sample"]):r for r in map(json.loads,raw.splitlines())}
    cases = []
    for change in (-.02,0.,.02):
        arm = demo._changed_forearm_length(demo.build_arm(), change)
        design = demo._digest(arm.model_dump(mode="json"))
        for mode in ("independent","carried"):
            previous, blocked, rows = None, False, []
            for i,s in enumerate(doc["samples"]):
                ref = controls[change,i]
                if (ref["design_sha256"],ref["trajectory_group_id"],ref["time_s"],ref["target_m"],
                    ref["initial_q_rad"]) != (design,group,s["t"],s["xyz"],list(demo.SEED)):
                    raise ValueError("Independent IK identity mismatch")
                seed = previous if mode == "carried" and i else demo.SEED
                row = dict(sample=i, time_s=s["t"], target_m=s["xyz"], source_row_id=ref["row_id"],
                           seed_rad=seed, status="blocked_after_failure", q_rad=None, residual_m=None,
                           within_limits=None, interval=None)
                rows.append(row)
                if blocked:
                    continue
                result = ref if mode == "independent" else demo.solve_position(
                    arm,s["xyz"],seed,ref["position_tolerance_m"],ref["output_limits_nm"],
                    ref["iterations_per_seed"],ref["assumed_density_kg_m3"])
                q = result["retarget_q_rad"]
                row.update(status=result["position_status"],q_rad=q,within_limits=bool(arm.within_limits(q,tol=0)),
                           residual_m=math.dist(forward_kinematics(arm,q).tool_position(),s["xyz"]))
                accepted = row["status"] == "reached" and row["within_limits"]
                if previous is not None and accepted:
                    row["interval"] = interval(previous,q,s["t"]-rows[-2]["time_s"],1.)
                previous = q if accepted else None
                blocked = mode == "carried" and not accepted
            cases.append(dict(change_m=change, design_sha256=design, mode=mode,rows=rows))
    first, second = cases[1]["rows"][:2]
    negative = dict(design_sha256=cases[1]["design_sha256"], mode="carried", samples=[0,1],
                    illustrative_cap_rad_s=.1, **interval(first["q_rad"],second["q_rad"],
                                                           second["time_s"]-first["time_s"],.1))
    return dict(schema="daedalus.demo_ik_schedule.v1",demo_id=doc["demo_id"],split=doc["split"],
                sources={SOURCE:source,CONTROL:CONTROL_HASH},trajectory_group_id=group,
                position_tolerance_m=.005, illustrative_joint_speed_cap_rad_s=1.,
                limit_negative_control=negative, scope=__doc__, cases=cases, cases_sha256=demo._digest(cases))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
