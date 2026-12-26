"""Fixed 250 ms post-task hold, from each gauge's achieved final key-tray state."""
import math

from . import embodiment_key_tray_schedule_frontier as frontier

TICKS = 8
CONTROL_HZ = 32
KEYS = ("q_rad", "qd_rad_s", "reference_q_rad")


def endpoint(record):
    leg = record["legs"][-1]
    phase = record["phases"]["mark_2"]
    if leg["status"] != "passed" or phase["status"] != "passed":
        return None
    run = leg["run"]
    if (frontier.data.digest(run["trace"]) != run["trace_sha256"] or phase["trace_sha256"] != run["trace_sha256"]
            or run["trace"][-1]["command"] is not None or run["ticks"] != 20):
        raise ValueError("Unverified final policy trace")
    return {k: run["trace"][-1][k] for k in KEYS}


def assess(run, state, protocol, caps):
    rows = run["trace"]
    if (any(rows[0][k] != state[k] for k in ("q_rad", "qd_rad_s")) or
            any(math.dist(row["reference_q_rad"],state["reference_q_rad"]) > 1e-14 for row in rows)):
        raise ValueError("Hold must continue the achieved state at its fixed final reference")
    witnesses = {}
    for name, metric, limit in [
        ("tcp_error_m", lambda r: r["error_m"], protocol["limits"]["goal_limit_m"]),
        ("joint_error_rad", lambda r: max(abs(q-r0) for q,r0 in zip(r["q_rad"],state["reference_q_rad"],strict=True)),
         protocol["joint_endpoint_limit_rad"]),
        ("speed_rad_s", lambda r: max(map(abs,r["qd_rad_s"])), protocol["terminal_speed_limit_rad_s"])]:
        peak = max(rows, key=metric)
        value = metric(peak)
        witnesses[name] = dict(peak=value, tick=peak["tick"], limit=limit, passed=math.isfinite(value) and value<=limit)
    passed = (all(run["checks"].values()) and all(w["passed"] for w in witnesses.values())
              and run["peak_requested_nm"] <= caps["requested_nm"] and run["stress_pa"] <= caps["stress_pa"])
    return dict(passed=passed, witnesses=witnesses, checks=run["checks"], trace_sha256=run["trace_sha256"],
                peak_requested_nm=run["peak_requested_nm"], stress_pa=run["stress_pa"], min_gap_mm=run["min_gap_mm"],
                displacement_m=run["displacement_m"], clipped_ticks=run["clipped_commands"], stop=run["stop"],
                trace=rows, stock_sha256=run["stock_sha256"])


def audit():
    from . import embodiment_key_tray_20tick as sim

    pin = frontier.data.dataset.pinned
    root = frontier.data.dataset.ROOT
    pairs = {w:pin(root/n,sha) for w,(n,sha) in frontier.SLOW.items()}
    baseline = pin(root/"embodiment-key-tray-dataset-v1.json", frontier.BASE_SHA)
    frontier.bind(baseline, pairs)
    protocol_name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol_sha = sim.prep.commission.PINS[protocol_name]
    protocol = pin(root/protocol_name, protocol_sha)
    dynamics = pin(sim.payload_trial.ARCHIVE, sim.HEAVY_SHA)
    donor = sim.source.radial.bc._changed_forearm_length(sim.source.radial.bc.build_arm(), -.02)
    results = {}
    for wall, parent in pairs.items():
        spec = parent["receipt"]["body"]
        arm = sim.source.transfer.wall.section_arm(donor,(40,80,float(wall)))
        state = endpoint(parent)
        if (sim.source.transfer.wall.properties(arm)["design_sha256"] != spec["design_sha256"]
                or protocol["limits"] != spec["limits"] or spec["task"]["payload_kg"] != .2):
            raise ValueError("Physical protocol mismatch")
        prefix = parent["scores"]["exploratory_full_route"]["candidate_at_revised_budget"]
        if state is None or prefix["status"] != "feasible":
            results[wall] = dict(status="blocked",prefix=prefix,hold=None)
            continue
        measure = sim.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        leg = parent["legs"][-1]
        run = sim.payload_trial.movement(arm,arm,measure,state,state["reference_q_rad"],leg["goal_m"],TICKS,
                dynamics["rotor_inertia_kg_m2"],protocol,mass=.2)
        hold = assess(run,state,protocol,spec["selection_caps"])
        results[wall] = dict(status="passed" if hold["passed"] else "failed", hold=hold,
                prefix_trace_sha256=leg["run"]["trace_sha256"], start_sha256=frontier.data.digest(state),
                design_sha256=spec["design_sha256"], policy_sha256=spec["policy_sha256"],goal_m=leg["goal_m"])
    return dict(schema="daedalus.key_tray_stationary_handoff.v1",sources=frontier.SLOW,protocol_sha256=protocol_sha,
                rotor_source_sha256=sim.HEAVY_SHA,wall_source_sha256=frontier.BASE_SHA,task_completion_s=3.75,
                hold_deadline_s=4., payload_kg=.2, rates_hz=[32,256],hold_ticks=TICKS, cases=results,
                scope="Retrospective synthetic post-task dwell; stationarity checked at controller ticks.")


if __name__=="__main__":
    print(frontier.data.dataset.prior.encoded(audit()),end="")
