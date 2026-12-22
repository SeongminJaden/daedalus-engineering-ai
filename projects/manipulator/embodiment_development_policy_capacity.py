"""Static point-payload capacity at the four frozen inspection holds per policy."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_development_policy_budget as budget

SOURCE = ("embodiment-development-policy-budget-v1.json",
          "af00c8d769870639e2acf3eeb2d853bec94ddeb1e1b3f5f0330b0b6d47b7c995")
LIMIT = 10.


def interval(offset, slope, limit=LIMIT):
    """Intersect a symmetric torque bound with nonnegative payload mass."""
    if not all(map(math.isfinite, (offset, slope, limit))) or limit < 0:
        raise ValueError("Invalid torque constraint")
    if slope == 0:
        return (0., math.inf) if abs(offset) <= limit else None
    a,b = sorted(((-limit-offset)/slope, (limit-offset)/slope))
    return (max(0.,a), b) if b >= max(0.,a) else None


def capacity(case, name, entry, arm):
    one = case["policies"][name]["one"]
    result = dict(policy=name, design_sha256=case["design_sha256"],
                  forearm_mass_kg=arm.link("forearm").mass_kg(2700.), forearm_length_m=case["forearm_length_m"])
    initial = entry["rollout"][0]
    if initial["q_rad"] != case["initial_q_rad"] or entry["selected_candidate_sha256"] != case["entry_sha256"]:
        raise ValueError("Changed start")
    sites = [(initial["q_rad"],initial["target_m"],initial["static_holding_torque_nm"],initial["goal_error_m"])]
    for s in one["sites"]:
        if s["status"] != "passed" or len(s["calls"]) != 1:
            return dict(result,status="incomplete_or_failed",capacity_kg=None)
        sites.append((s["calls"][0]["screen"]["retarget_q_rad"],s["goal_m"],
                      s["calls"][0]["screen"]["static_holding_torque_nm"],s["final_error_m"]))
    if len(sites) != 4:
        return dict(result,status="incomplete_or_failed",capacity_kg=None)
    g = gravity_vector()
    upper, lower = math.inf, 0.
    witnesses, holds = [], []
    for i,(q,target,archived,error) in enumerate(sites):
        pose = forward_kinematics(arm,q)
        point = pose.tool_position()
        actual = math.dist(point,target)
        zero = joint_torques(arm,q,2700.)
        if abs(actual-error)>1e-12 or actual>budget.GOAL_TOL or not np.allclose(zero,archived,rtol=0,atol=1e-12):
            raise ValueError("Changed archived pose, task gate or unloaded gravity")
        unit = joint_torques(arm,q,2700.,tip_force_n=g,include_gravity=False)
        moments = [-np.dot(pose.joint_axes[j.name],np.cross(point-pose.joint_origins[j.name],g))
                   for j in arm.actuated_joints()]
        if not np.allclose(unit,moments,rtol=0,atol=1e-12):
            raise ValueError("Force/lever-arm cross-check failed")
        holds.append(dict(site=i,q_rad=q,goal_error_m=actual,unloaded_nm=zero.tolist(),slope_nm_per_kg=unit.tolist()))
        for j,(base,slope) in enumerate(zip(zero,unit,strict=True)):
            bounds = interval(base,slope)
            if bounds is None:
                return dict(result,status="infeasible",capacity_kg=None)
            lower = max(lower,bounds[0])
            if math.isfinite(bounds[1]) and bounds[1] <= upper:
                if bounds[1] < upper:
                    witnesses = []
                upper = bounds[1]
                witnesses.append(dict(site=i,joint=j+1,sign=int(np.sign(slope))))
    if lower>upper:
        return dict(result,status="infeasible",capacity_kg=None)
    if not math.isfinite(upper):
        return dict(result,status="unbounded",capacity_kg=None,minimum_payload_kg=lower,holds=holds)
    def replay(m):
        return max(float(max(abs(joint_torques(arm,q,2700.,tip_force_n=m*g)))) for q,*_ in sites)
    at, beyond = replay(upper), replay(upper+.001)
    if abs(at-LIMIT)>1e-10 or beyond<=LIMIT:
        raise ValueError("Static capacity failed forward replay")
    return dict(result,status="bounded",minimum_payload_kg=lower,capacity_kg=upper,witnesses=witnesses,
                holds=holds,peak_at_boundary_nm=at,over_bound_payload_kg=upper+.001,peak_over_bound_nm=beyond)


def lightest(rows, mass):
    if not math.isfinite(mass) or mass < 0:
        raise ValueError("Expected finite nonnegative requested payload")
    eligible = [r for r in rows if r["status"] in ("bounded","unbounded") and mass>=r["minimum_payload_kg"]
                and (r["status"]=="unbounded" or mass<=r["capacity_kg"])]
    return [r["design_sha256"] for r in eligible if r["forearm_mass_kg"] == min(v["forearm_mass_kg"] for v in eligible)]


def study():
    data = budget.load(*SOURCE)
    start = budget.load(*budget.ENTRY)
    results = []
    for c in data["cases"]:
        entry, = [s for s in start["cases"] if s["rollout"][0]["design_sha256"]==c["design_sha256"]]
        arm = budget.bc._changed_forearm_length(budget.bc.build_arm(),entry["forearm_change_m"])
        if budget.bc._digest(arm.model_dump(mode="json")) != c["design_sha256"]:
            raise ValueError("Changed design")
        for p in ("teacher","clone"):
            results.append(capacity(c,p,entry,arm))
    edges = {0.}
    policies = {p:[r for r in results if r["policy"]==p] for p in ("teacher","clone")}
    for r in results:
        if r["status"] in ("bounded","unbounded"):
            edges.add(r["minimum_payload_kg"])
            if r["capacity_kg"] is not None:
                edges.add(r["capacity_kg"])
    ordered = sorted(edges)
    decisions = []
    for i,x in enumerate(ordered):
        y = ordered[i+1] if i+1<len(ordered) else None
        probe = (x+y)/2 if y is not None else x+1
        decisions.append(dict(boundary_kg=x,at_boundary={p:lightest(rs,x) for p,rs in policies.items()},
                              open_until_kg=y,on_open_interval={p:lightest(rs,probe) for p,rs in policies.items()}))
    frontier = {}
    for p,rows in policies.items():
        bounded = [r for r in rows if r["status"]=="bounded"]
        frontier[p] = [r["design_sha256"] for r in bounded if not any(
            s["forearm_mass_kg"]<=r["forearm_mass_kg"] and s["capacity_kg"]>=r["capacity_kg"] and
            (s["forearm_mass_kg"]<r["forearm_mass_kg"] or s["capacity_kg"]>r["capacity_kg"]) for s in bounded)]
    return dict(schema="daedalus.inspection_policy_static_capacity.v1",source_sha256=SOURCE[1],entry_sha256=budget.ENTRY[1],
                split=data["split"],trajectory_group_id=data["trajectory_group_id"],checkpoint_sha256=data["checkpoint_content_sha256"],
                teacher_sha256=data["teacher_sha256"],limit_nm=LIMIT,results=results,decisions=decisions,
                bounded_mass_capacity_pareto=frontier,
                scope="Equal 10 Nm illustrative holding limits, gravity at TCP, four archived unloaded poses. "
                      "Inclusive boundaries and open intervals are reported separately. The load does not change poses. "
                      "No loaded policy rollout, dynamics, pathwise clearance, strength, thermal or hardware rating.")


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
