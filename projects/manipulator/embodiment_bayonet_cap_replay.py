"""Replay frozen bayonet references with a fixed 3.50 N·m clamp at the existing releases."""
import json
from . import embodiment_bayonet_socket_transfer as parent

source = parent.source
SHA = "57ed4bd0fc0fc5737c9eb2f5fa38c64ce052fa11315af3e09c286ec9392c16c1"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-bayonet-cap-replay-v1.json")


def apply_cap(arm, measure, case, baseline_limits, cap):
    limits = dict(baseline_limits, torque_cap_nm=cap)
    identity = case["identity"]
    inertia = identity["inertia_kg_m2"]
    original = case["modes"]["adapted"]["legs"]
    state = original[0]["start"]
    if source.digest(state) != identity["start_sha256"]:
        raise ValueError("Commissioning release mismatch")
    rows = []
    for leg in original:
        old = leg["outcome"]
        base = old["run"] if old else None
        row = dict(goal_m=leg["goal_m"], deadline_s=leg["deadline_s"], baseline_status=leg["status"],
                   baseline_trace_sha256=base["trace_sha256"] if base else None,
                   baseline_peak_requested_nm=base["peak_requested_nm"] if base else None,
                   fixed_trace_margin_nm=cap-base["peak_requested_nm"] if base else None,
                   status="blocked", start_state_sha256=None, command_m=None, reference_sha256=None, run=None)
        rows.append(row)
        if state is None:
            continue
        row["start_state_sha256"] = source.digest(state)
        if state != leg["start"]:
            row["status"] = "unassessed_changed_request_state"
            state = None
            continue
        if base is None:
            row["status"] = leg["status"]
            state = None
            continue
        endpoint = old["ik"]["retarget_q_rad"]
        if (source.digest(base["trace"]) != base["trace_sha256"]
                or source.digest([identity["drive"], state, leg["goal_m"], old["decision"]["command_m"]]) != old["execution_key"]):
            raise ValueError("Archived command or trace mismatch")
        run = parent.rail.edge.prior.transfer.replay(arm, measure, state, endpoint, leg["goal_m"], limits, inertia, inertia)
        if row["fixed_trace_margin_nm"] >= 0 and base["clipped_commands"] == 0 and run != base:
            raise ValueError("Nonbinding clamp changed replay")
        row.update(status="passed" if run["passed"] else "failed", command_m=old["decision"]["command_m"],
                   branch=old["decision"]["branch"], reference_sha256=source.digest(endpoint), run=run)
        state = {k: run["trace"][-1][k] for k in parent.rail.STATE} if run["passed"] else None
    return rows


def audit():
    data = source.radial.previous.pinned(parent.ARCHIVE, SHA)
    cap = data["choices"]["lower_torque"]["budgets"]["requested_torque_nm"]
    if cap != 3.5 or data["limits"]["torque_cap_nm"] != 4.0:
        raise ValueError("Different cap scenario")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor, (40, 80, 3.5))
    measure = parent.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    design_sha = source.transfer.wall.properties(arm)["design_sha256"]
    cases = {}
    for part, case in data["task"]["cases"].items():
        if case["identity"]["arm_sha256"] != design_sha or case["identity"]["drive"] != part:
            raise ValueError("Assembly identity mismatch")
        rows = apply_cap(arm, measure, case, data["limits"], cap)
        cases[part] = dict(identity=case["identity"], marks=rows, passed=sum(r["status"] == "passed" for r in rows),
                           required=len(rows), all_marks_pass=all(r["status"] == "passed" for r in rows))
    return dict(schema="daedalus.bayonet_cap_replay.v1", baseline_sha256=SHA, protocol=data["protocol"],
                task_sha256=data["task"]["task_sha256"], baseline_limits=data["limits"], active_cap_nm=cap,
                decision_seal_sha256=data["decision_seal_sha256"],
                original_budget_choices={name: item["candidate"] for name, item in data["choices"].items()},
                commissioning_under_changed_cap=None, cases=cases)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
