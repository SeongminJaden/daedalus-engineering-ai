"""Sequential fixed-budget TCP correction on the registered, synthetic held-out arch."""
import json

from . import embodiment_arch_tcp_step_budget as local

SOURCE = ("embodiment-arch-tcp-step-budget-v1.json",
          "10299f6f2f60c0a80b1beb159082ea5995258cf191a2fc3b0eea5471b3083344")


def follow(arm, goals, seed, mode, protocol, limit):
    """Stop at the first missed waypoint and record the rest as unattempted."""
    q = seed
    sites = []
    for goal in goals:
        if q is None:
            sites.append(dict(goal_m=goal, status="unattempted_after_timeout", seed_rad=None, trial=None))
            continue
        trial = local.trial(arm, q, goal, mode, protocol["step_limit_rad"], protocol, limit)
        sites.append(dict(goal_m=goal, status="reached" if trial["passed"] else "timeout", seed_rad=q, trial=trial))
        q = trial["updates"][-1]["q_after_rad"] if trial["passed"] else None
    return sites


def study():
    fixed = local.base.fixed
    bc = fixed.bc
    budget = fixed.load(*SOURCE)
    protocol = fixed.load(*local.diagnostic.SOURCE)
    if (budget["protocol_source_sha256"] != local.diagnostic.SOURCE[1]
            or protocol["contract"] != fixed.clone.contract()):
        raise ValueError("Protocol or checkpoint differs")
    first = {s["pair_id"]:s for s in budget["rows"] if s["site"] == 0}
    rows = []
    for row in protocol["rows"]:
        start = first.pop(row["pair_id"])
        arm = bc._changed_forearm_length(bc.build_arm(), row["forearm_change_m"])
        arm.tool_offset_m += protocol["extension_local_x_m"]
        if (bc._digest(arm.model_dump(mode="json")) != row["actual_design_sha256"]
                or start["seed_rad"] != protocol["seed_rad"] or row["task"]["split"] != "held_out"
                or start["task_id"] != row["task"]["task_id"]):
            raise ValueError("Held-out route, arm or seed differs")
        control, = (c for c in start["cases"] if c["cap_rad"] == protocol["step_limit_rad"])
        for mode in local.MODES:
            sites = follow(arm, row["task"]["xyz_m"], protocol["seed_rad"], mode, protocol, budget["max_updates"])
            if sites[0]["trial"] != control["results"][mode]:
                raise ValueError("First waypoint differs from archived local control")
            updates = [u for s in sites if s["trial"] for u in s["trial"]["updates"]]
            rows.append(dict(task=row["task"], pair_id=row["pair_id"], design_sha256=row["actual_design_sha256"],
                             forearm_change_m=row["forearm_change_m"], mode=mode, sites=sites,
                             achieved_all=all(s["status"] == "reached" for s in sites), updates=len(updates),
                             policy_calls=sum(u["response"] is not None for u in updates)))
    if first:
        raise ValueError("Unmatched archived local controls")
    return dict(schema="daedalus.arch_tcp_route_budget.v1", sources=dict([SOURCE,local.diagnostic.SOURCE]),
                contract_sha256=budget["contract_sha256"], max_updates_per_site=budget["max_updates"],
                step_limit_joint_norm_rad=protocol["step_limit_rad"], damping_m_per_rad=protocol["damping_m_per_rad"],
                goal_tolerance_m=protocol["goal_tolerance_m"], extension_local_x_m=protocol["extension_local_x_m"],
                rows=rows, scope="Previously evaluated synthetic arch family. Sequential kinematic waypoints, "
                "with each achieved joint state carried into the next target. No command clock, continuous "
                "path tracking, dynamics, collision or hardware assessment.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
