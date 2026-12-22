"""Compare two joint velocity strategies on the frozen inspection-stair task."""
from collections import defaultdict
import json
import numpy as np

from . import embodiment_development_posture_task as parent

SOURCE = ("embodiment-development-posture-task-v1.json",
          "4c2b69c3f08e01c57e335433035687b36222ab002580b5ee86e1251eacd78da9")
model = parent.model
PAIRED = ("policy_sha256", "demo_sha256", "trajectory_group_id", "design_sha256", "pair_id",
          "step", "time_s", "target_m", "split", "configured_dt_s", "speed_limits_rad_s",
          "acceleration_limits_rad_s2", "torque_limits_nm", "payload_kg", "position_tolerance_m")


def summarize(rows):
    speeds = np.array([r["qd_rad_s"] for r in rows])
    # Count sign changes across nonzero velocities, including those separated by rest.
    reversals = []
    for series in speeds.T:
        moving = series[abs(series) > 1e-12]
        reversals.append(int(np.count_nonzero(moving[1:] * moving[:-1] < 0)))
    completed = rows[-1]["termination_reason"] == "completed"
    return dict(**model.scores(rows), completed=completed, sampled_ticks=len(rows),
                joint_limit_stopped=rows[-1]["termination_reason"] == "joint_limit",
                terminal_joint_speed_max_rad_s=float(max(abs(speeds[-1]))) if completed else None,
                joint_direction_reversals=reversals,
                failed_tracking_steps=[r["step"] for r in rows if r["goal_error_m"] > r["position_tolerance_m"]])


def ranking(cases, strategy, key, maximize=False):
    """Rank only completed, equally sampled trajectories. Preserve metric ties."""
    groups = defaultdict(list)
    incomplete = []
    for c in cases:
        summary = c[strategy]["summary"]
        if not summary["completed"] or summary["sampled_ticks"] != 28:
            incomplete.append(c["forearm_length_m"])
        else:
            groups[summary[key]].append(c["forearm_length_m"])
    return dict(ordered_tie_groups_m=[groups[k] for k in sorted(groups, reverse=maximize)], incomplete_m=incomplete)


def study():
    source = parent.postures.prior.load(*SOURCE)
    cases = []
    for c in source["cases"]:
        archived = c["rollout"]
        if (len(archived) != 28 or any(r["split"] != "development" for r in archived)
                or not c["selected_approach_passes"]):
            raise ValueError("Unverified development handoff or schedule")
        delta = c["forearm_change_m"]
        arm = model._changed_forearm_length(model.build_arm(), delta)
        case = dict(forearm_length_m=arm.link("forearm").length_m, forearm_change_m=delta,
                    design_sha256=archived[0]["design_sha256"], selected_candidate_sha256=c["selected_candidate_sha256"])
        for key, braking in (("baseline", False), ("stopping_distance", True)):
            rows = list(model.rollout_rows(model.DATA/"embodiment-policy-v1.json", model.DATA/"embodiment-demo-development-v1.json",
                                          .05, expected_split="development", accelerations=(8.,)*6, braking=braking,
                                          length_changes=(delta,), initial_q_rad=archived[0]["q_rad"]))
            if not braking and rows != archived:
                raise ValueError("Baseline differs from archived trajectory")
            if (len(rows) > len(archived) or rows[0]["q_rad"] != archived[0]["q_rad"]
                    or rows[0]["qd_rad_s"] != archived[0]["qd_rad_s"]
                    or any(r[k] != old[k] for r, old in zip(rows, archived) for k in PAIRED)):
                raise ValueError("Changed common inputs")
            case[key] = dict(summary=summarize(rows), trajectory_sha256=model._digest(rows), rows=rows)
        cases.append(case)
    common = ("trajectory_group_id", "policy_sha256", "demo_sha256", "pair_id", "time_s", "target_m")
    schedules = {model._digest([[r[k] for k in common] for r in c["baseline"]["rows"]]) for c in cases}
    if len(schedules) != 1:
        raise ValueError("Geometry comparisons must share the task and policy")
    ranks = {}
    for metric in ("peak_error_m", "rms_error_m", "terminal_error_m", "within_tolerance_ticks"):
        order = {s:ranking(cases, s, metric, metric == "within_tolerance_ticks") for s in ("baseline", "stopping_distance")}
        ranks[metric] = dict(**order, changed=order["baseline"] != order["stopping_distance"])
    if [c["forearm_change_m"] for c in cases] != [-.02,0.,.02]:
        raise ValueError("Missing design")
    paired_endpoints = all(c[s]["summary"]["completed"] for c in (cases[0], cases[-1]) for s in ("baseline","stopping_distance"))
    def effect(c):
        return c["stopping_distance"]["summary"]["peak_error_m"] - c["baseline"]["summary"]["peak_error_m"]
    return dict(schema="daedalus.inspection_retarget_braking.v1", source_sha256=SOURCE[1],
                split="development", common_schedule_sha256=schedules.pop(), trajectory_group_id=archived[0]["trajectory_group_id"], cases=cases, ranks=ranks,
                peak_error_strategy_effect_short_minus_long_m=effect(cases[0])-effect(cases[-1]) if paired_endpoints else None,
                scope="One synthetic development demonstration, three paired arm geometries. Cartesian policy fixed; "
                      "only stopping-distance velocity choice changes. Zero payload; static torque and joint travel evaluated. "
                      "No learned policy, actual actuator dynamics, continuous collision proof, or held-out evaluation.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
