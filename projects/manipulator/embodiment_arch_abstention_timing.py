"""Kinematic timing of independent fallback candidates on the archived arch probe.

Each refused local target starts at the arm-specific seed at rest. A hypothetical
scalar quintic ends at rest at the saved direct-position IK solution. The analytic
duration applies only to that joint path under illustrative uniform 1 rad/s and
8 rad/s² caps. Stock flags describe endpoints only. No policy action is issued,
and no torque, collision-free approach, hardware execution or task time is inferred.
"""
import json
import math

from . import embodiment_arch_policy_coverage as gate
from . import embodiment_arch_probe_support_map as mapping
from .embodiment_demo_pose_schedule import SPEED, ACC
from .embodiment_development_approach import required_duration


def study():
    loader = gate.source.fixed.load
    digest = gate.source.fixed.bc._digest
    issued = loader(gate.SOURCE,gate.SHA)
    map_name = "embodiment-arch-probe-support-map-v1.json"
    map_sha = issued["sources"][map_name]
    src = loader(map_name,map_sha)
    roster = loader(*mapping.SOURCE)
    if (src["task"] != issued["task"] or digest(src["policy"]) != issued["contract_sha256"]
            or src["sources"][mapping.SOURCE[0]] != mapping.SOURCE[1]):
        raise ValueError("Mismatched policy or seed roster")
    pairs = []
    for pair in issued["pairs"]:
        case, = [c for c in src["cases"] if c["design_sha256"] == pair["design_sha256"]]
        original, = [c for c in roster["cases"] if c["design_sha256"] == pair["design_sha256"]]
        q0 = original["seed_rad"]
        if (digest(q0) != pair["seed_sha256"] or case["seed_sha256"] != pair["seed_sha256"]
                or case["pair_id"] != pair["pair_id"] or case["height_mm"] != 90):
            raise ValueError("Mismatched seed or design")
        rows = []
        for s,r in zip(case["sites"],pair["rows"],strict=True):
            if s["status"] != r["gate"] or any(s[k] != r[k] for k in ("target_sha256","name","goal_m")):
                raise ValueError("Mismatched gate or target")
            ik = s["direct_ik"]
            row = dict(name=s["name"],target_sha256=s["target_sha256"],goal_m=s["goal_m"],gate=r["gate"],
                       source_position_status=ik["position_status"],source_response_sha256=r["response_sha256"],
                       role="negative_control" if s["name"]=="unreachable_control" else "local_probe",
                       duration_s=None)
            rows.append(row)
            if r["gate"] == "evaluated":
                row["status"] = "issued_no_fallback"
                continue
            if r["gate"] != "abstained" or s["response"] is not None or s["request"] is not None:
                raise ValueError("Undocumented policy execution")
            if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
                row["status"] = "ik_unavailable"
                continue
            q1 = ik["retarget_q_rad"]
            travel = [abs(x-y) for x,y in zip(q0,q1,strict=True)]
            span = max(travel)
            speed_time = 1.875*span/SPEED
            acceleration_time = math.sqrt((10/math.sqrt(3))*span/ACC)
            duration = required_duration(span)
            if duration != max(speed_time,acceleration_time) and not math.isclose(duration,max(speed_time,acceleration_time),rel_tol=1e-14):
                raise ValueError("Inconsistent scenario caps")
            row.update(status="kinematic_candidate",duration_s=duration,joint_travel_rad=travel,
                       destination_q_sha256=digest(q1),governing_joint_index_zero_based=travel.index(span),
                       speed_duration_s=speed_time,acceleration_duration_s=acceleration_time,
                       endpoint_nonadjacent_clear=s["direct_stock"]["nonadjacent_clear"],
                       rigid_ik_residual_m=ik["retarget_error_m"])
        pairs.append(dict(**{k:pair[k] for k in ("design_sha256","pair_id","seed_sha256","forearm_change_m")},rows=rows))
    short, nominal = sorted(pairs,key=lambda p:p["forearm_change_m"])
    comparison = []
    for a,b in zip(short["rows"],nominal["rows"],strict=True):
        if a["target_sha256"] != b["target_sha256"]:
            raise ValueError("Cross-arm target mismatch")
        times = [a["duration_s"],b["duration_s"]]
        comparison.append(dict(name=a["name"],target_sha256=a["target_sha256"],
                               common_minimum_s=None if None in times else max(times),
                               nominal_minus_short_s=None if None in times else times[1]-times[0]))
    return dict(schema="daedalus.arch_abstention_timing.v1",scope=__doc__,sources={
                    gate.SOURCE:gate.SHA,map_name:map_sha,mapping.SOURCE[0]:mapping.SOURCE[1]},
                task=issued["task"],checkpoint_file_sha256=issued["checkpoint_file_sha256"],
                contract_sha256=issued["contract_sha256"],speed_cap_rad_s=SPEED,acceleration_cap_rad_s2=ACC,
                cases=pairs,paired= comparison)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
