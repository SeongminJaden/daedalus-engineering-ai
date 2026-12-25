"""Replay 56 moving ticks and 16 stationary-reference ticks on the placement-02 fourth leg."""
import json

import numpy as np

from . import embodiment_radial_vertical_wall_fourth_retiming as parent

PARENT = "b81653bbb63fef1f74f1de994ab3e60a804aa7440ae3d30679e7b08594efdc00"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-radial-vertical-wall-fourth-hold-v1.json")
timing = parent.timing


def check_prefix(trace, control):
    if len(control) != 57 or len(trace) < 57 or trace[:56] != control[:56]:
        raise ValueError("Movement trace differs before hold")
    # The previous terminal sample had no outgoing command. The hold now supplies one.
    if control[56]["command"] is not None or dict(trace[56], command=None) != control[56]:
        raise ValueError("Movement terminal state differs before hold")


def audit():
    paths = parent.source.suffix.paths
    src = paths.radial.previous.pinned(parent.ARCHIVE, PARENT)
    control = src["run"]
    donor = paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(), -.02)
    arm = paths.transfer.wall.section_arm(donor, (40, 80, 4))
    if (src["properties"] != paths.transfer.wall.properties(arm)
            or (src["control_hz"], src["plant_hz"], src["kp"], src["kd"], src["payload_kg"]) != (32, 256, 36, 12, .125)
            or (src["ticks"], src["deadline_s"], src["start_s"]) != (56, 5.75, 4.)
            or timing.digest(control["trace"]) != control["trace_sha256"]
            or {k for k, v in control["checks"].items() if not v} != {"tracking"}):
        raise ValueError("Incompatible source geometry, movement or clock")
    state = src["handoff"]
    endpoint = src["endpoint_q_rad"]
    knots = [state["reference_q_rad"], endpoint, endpoint]
    periods = [56, 16]
    loaded = timing.physics.loaded
    refs = [dict(time_s=i/32, reference_q_rad=loaded.reference(knots, periods, i)[0].tolist()) for i in range(73)]
    run, beam = loaded.phase(arm, np.array(state["q_rad"]), np.array(state["qd_rad_s"]), knots,
                             periods, src["goal_m"], refs, src["limits"])
    trace = run["trace"]
    check_prefix(trace, control["trace"])
    measure = timing.physics.schedule.stock_evaluator(arm)
    stock = [measure(row) for row in trace]
    bad = [dict(tick=s["hold_tick"], pair=p) for s in stock for p in s["pairs"] if p["status"] != "positive_gap"]
    checks = dict(**beam["checks"], completed=run["completed"] and trace[-1]["tick"] == 72,
                  travel=run["stop"] is None, unclipped=run["clipped_commands"] == 0,
                  stock=not bad and all(len(s["pairs"]) == 10 for s in stock))
    errors = {s["tick"]: s["task_error_m"] for s in trace}
    return dict(schema="daedalus.radial_vertical_wall_fourth_hold.v1", sources={parent.ARCHIVE.name:PARENT},
                **{k:src[k] for k in ("task","model_sha256","properties","request","decision","goal_m","handoff",
                                      "prefix_terminal_trace_sha256","achieved_commissioning","kp","kd","control_hz",
                                      "plant_hz","payload_kg","limits","start_s","selected_seed","ik_sha256","endpoint_q_rad")},
                periods_ticks=periods, movement_control_trace_sha256=control["trace_sha256"],
                deadline_errors=[dict(tick=i, task_time_s=src["start_s"]+i/32, error_m=errors.get(i)) for i in (40,56,72)],
                trace=trace, trace_sha256=timing.digest(trace), references_sha256=timing.digest(refs),
                metrics=timing.physics.parent.metrics(run, beam), checks=checks, passes=all(v is True for v in checks.values()),
                peak_applied_nm=max(abs(x) for s in trace if s["command"] for x in s["command"]["applied_nm"]),
                stock_sha256=timing.digest(stock), min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),
                failed_pairs=bad, successor_runs=[], scope="One fixed terminal hold on a reused synthetic leg")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
