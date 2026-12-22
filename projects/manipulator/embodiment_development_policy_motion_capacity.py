"""Sampled inverse payload capacity on the six frozen inspection-stair waypoint sequences."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics, gravity_vector
from physics.dynamics.equations import inverse_dynamics
from . import embodiment_development_policy_capacity as static
from .embodiment_behavior_clone_dynamics import quintic
from .embodiment_forward import point_terms

SOURCE = ("embodiment-development-policy-capacity-v1.json",
          "e7a7de7b81869c5d9d95ea0ca4e822ea9349f566484f8b2e71fe7ea099a5572c")


def force_slope(arm,q,v,a):
    """Independent Cartesian acceleration by central FK difference on a local q(t)."""
    h = .0002
    pose = forward_kinematics(arm,q)
    p = pose.tool_position()
    p_plus = forward_kinematics(arm,q+h*v+.5*h*h*a).tool_position()
    p_minus = forward_kinematics(arm,q-h*v+.5*h*h*a).tool_position()
    force = ((p_plus-p)+(p_minus-p))/h**2 - gravity_vector()
    return np.array([pose.joint_axes[j.name] @ np.cross(p-pose.joint_origins[j.name],force)
                     for j in arm.actuated_joints()])


def screen(samples, arm, static_kg):
    lower, upper, witness = 0., math.inf, None
    for r in samples:
        for j,(base,slope) in enumerate(zip(r["unloaded_nm"],r["unit_nm_per_kg"],strict=True)):
            bounds = static.interval(base,slope)
            if bounds is None:
                return dict(status="infeasible",capacity_kg=None,failure=[r["segment"],r["index"],j+1])
            lower = max(lower,bounds[0])
            if bounds[1]<upper:
                upper, witness = bounds[1], (r,j)
    if lower>upper:
        return dict(status="infeasible",capacity_kg=None,lower_required_kg=lower,upper_allowed_kg=upper)
    if witness is None:
        return dict(status="unbounded",minimum_payload_kg=lower,capacity_kg=None)
    row,j = witness
    q,v,a = (np.asarray(row[k]) for k in ("q_rad","qd_rad_s","qdd_rad_s2"))
    independent = force_slope(arm,q,v,a)
    base = inverse_dynamics(arm,q,v,a,2700.)
    direct = lambda m: float((base+m*independent)[j])
    at,over = direct(upper),direct(upper+.001)
    if abs(abs(at)-static.LIMIT)>1e-6 or abs(over)<=static.LIMIT:
        raise ValueError("Independent force replay did not verify capacity")
    return dict(status="bounded",capacity_kg=upper,minimum_payload_kg=lower,loss_from_static_kg=static_kg-upper,
                static_payload_passes=lower<=static_kg<=upper,
                witness=dict(segment=row["segment"],fine_grid_index=row["index"],time_s=row["time_s"],joint=j+1,
                             signed_boundary_nm=at,signed_plus_1g_nm=over,unit_torque_difference_nm_per_kg=float(
                                 np.max(abs(independent-row["unit_nm_per_kg"])))))


def evaluate(parent,arm,times):
    result = {k:parent[k] for k in ("policy","design_sha256","forearm_length_m","forearm_mass_kg")}
    if parent["status"]!="bounded" or len(parent.get("holds",[]))!=len(times):
        return dict(result,status="upstream_unassessed",fine=None,coarse=None)
    samples,extrema = [],[]
    checks = []
    for seg,(start,end) in enumerate(zip(parent["holds"],parent["holds"][1:])):
        qa,qb = map(np.asarray,(start["q_rad"],end["q_rad"]))
        dt = times[seg+1]-times[seg]
        travel = np.abs(qb-qa)
        extrema.append(dict(segment=seg,peak_speed_rad_s=float(1.875*max(travel)/dt),
                            peak_acceleration_rad_s2=float(10/math.sqrt(3)*max(travel)/dt**2),
                            max_joint_travel_rad=float(max(travel)),
                            within_joint_travel=bool(arm.within_limits(qa,tol=0.) and arm.within_limits(qb,tol=0.))))
        for index in range(41):
            u = index/40
            q,v,a = quintic(qa,qb,u,dt)
            if index in (0,40):
                q = qa if index==0 else qb
            base = inverse_dynamics(arm,q,v,a,2700.)
            m,g,c = point_terms(arm,q,v,1.,(0.,0.,0.))
            unit = m@a + g+c
            if index in (0,40):
                hold = start if index==0 else end
                differences = [float(np.max(abs(base-hold["unloaded_nm"]))),float(np.max(abs(unit-hold["slope_nm_per_kg"])))]
                if max(differences)>1e-10:
                    raise ValueError("Frozen stationary endpoint did not replay")
                checks.append(dict(site=hold["site"],unloaded_difference_nm=differences[0],slope_difference_nm_per_kg=differences[1]))
            samples.append(dict(segment=seg,index=index,time_s=times[seg]+dt*u,q_rad=q.tolist(),qd_rad_s=v.tolist(),
                                qdd_rad_s2=a.tolist(),unloaded_nm=base.tolist(),unit_nm_per_kg=unit.tolist()))
    fine = screen(samples,arm,parent["capacity_kg"])
    coarse = screen([r for r in samples if r["index"]%2==0],arm,parent["capacity_kg"])
    if (fine["status"]==coarse["status"]=="bounded" and fine["capacity_kg"]>coarse["capacity_kg"]):
        raise ValueError("Nested grid increased capacity")
    return dict(result,status="assessed",static_capacity_kg=parent["capacity_kg"],coarse=coarse,fine=fine,
                static_endpoint_checks=checks,analytic_extrema=extrema,samples=samples)


def study():
    budget = static.budget
    doc = budget.load(*SOURCE)
    data = budget.load(*static.SOURCE)
    demo, digest = budget.load_demo(budget.bc.ROOT/"embodiment-demo-development-v1.json","development")
    if digest!=data["demo_sha256"] or doc["source_sha256"]!=static.SOURCE[1]:
        raise ValueError("Changed frozen source")
    times = [r["t"] for r in demo["samples"]]
    entries = budget.load(*budget.ENTRY)["cases"]
    rows = []
    for p in doc["results"]:
        entry, = [e for e in entries if e["rollout"][0]["design_sha256"]==p["design_sha256"]]
        arm = budget.bc._changed_forearm_length(budget.bc.build_arm(),entry["forearm_change_m"])
        if budget.bc._digest(arm.model_dump(mode="json"))!=p["design_sha256"]:
            raise ValueError("Changed arm")
        rows.append(evaluate(p,arm,times))
    feasible = [{**r, **r["fine"]} for r in rows if r.get("fine")]
    edges = sorted({0.} | {r["capacity_kg"] for r in feasible if r["status"]=="bounded"} |
                   {r["minimum_payload_kg"] for r in feasible if r["status"] in ("bounded","unbounded")})
    def choice(m):
        return {p:static.lightest([r for r in feasible if r["policy"]==p],m) for p in ("teacher","clone")}
    decisions = [dict(boundary_kg=x,at_boundary=choice(x),open_until_kg=y,
                      on_open_interval=choice((x+y)/2 if y is not None else x+1)) for x,y in zip(edges,edges[1:]+[None])]
    frontiers = {}
    for p in ("teacher","clone"):
        candidates=[r for r in feasible if r["policy"]==p and r["status"]=="bounded"]
        frontiers[p]=[r["design_sha256"] for r in candidates if not any(
            s["forearm_mass_kg"]<=r["forearm_mass_kg"] and s["capacity_kg"]>=r["capacity_kg"] and
            (s["forearm_mass_kg"]<r["forearm_mass_kg"] or s["capacity_kg"]>r["capacity_kg"]) for s in candidates)]
    return dict(schema="daedalus.inspection_policy_motion_capacity.v1",static_sha256=SOURCE[1],policy_budget_sha256=doc["source_sha256"],
                demo_sha256=digest,trajectory_group_id=doc["trajectory_group_id"],split="development",demo_times_s=times,
                teacher_sha256=data["teacher_sha256"],checkpoint_sha256=data["checkpoint_content_sha256"],
                coarse_samples_per_segment=21,fine_samples_per_segment=41,results=rows,decisions=decisions,
                bounded_mass_capacity_pareto=frontiers,scope="Rest at each achieved waypoint and quintic joint motion over "
                "the demonstration time gaps are imposed assumptions. 10 Nm ideal joint limit; gravity and translational "
                "point inertia at TCP. Sampled inverse demand, no loaded feedback, continuous torque bound or hardware rating.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
