"""Evaluate a single acceleration blend across the archived panel clock phases."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import sys

from . import embodiment_cartesian_command_phase as clock

base = clock.base
velocity = clock.position.previous
POSITION_SOURCE = ("embodiment-cartesian-command-phase-v1.json",
                   "25d6359149fc260a2cfc9943d18cf95bf29c6147a4c8609b9ac66f40a3e22bef")
VELOCITY_SOURCE = clock.position.SOURCE
ALPHAS = (0., .25, .5, .75, 1.)


def acceleration(alpha, *args):
    if alpha == 0:
        return velocity.average_acceleration(*args)
    if alpha == 1:
        return clock.position.position_acceleration(*args)
    return ((1 - alpha) * velocity.average_acceleration(*args)
            + alpha * clock.position.position_acceleration(*args))


def evaluate(case, controls, route):
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(), case["forearm_delta_m"])
    trial = route["policies"][case["policy"]]
    if (bc._digest(arm.model_dump(mode="json")) != case["design_sha256"]
        or bc._digest(trial) != case["reference_sha256"]
        or any(case[k] != controls[k] for k in ("design_sha256", "reference_sha256", "segment_s", "task_id"))):
        raise ValueError("Unmatched baseline or route")
    results = []
    for alpha in ALPHAS:
        for parent in case["runs"]:
            phase, hz = parent["phase"], parent["plant_hz"]
            if alpha == 1:
                run = {k:v for k,v in parent.items() if k not in ("phase", "control_sha256")}
                origin = POSITION_SOURCE[0]
            elif alpha == 0 and phase == 0:
                run, = (p["average_acceleration_run"] for p in controls["pairs"]
                        if p["average_acceleration_run"]["plant_hz"] == hz)
                origin = VELOCITY_SOURCE[0]
            else:
                run = base.replay(arm, trial, case["segment_s"], hz,
                                  hold_acceleration=partial(acceleration, alpha), command_phase=phase)
                origin = "replayed"
            if (run["sites"][0] != parent["sites"][0]
                or [s["time_s"] for s in run["sites"]] != [s["time_s"] for s in parent["sites"]]
                or (not run["failure"] and [c["time_s"] for c in run["commands"]] !=
                    [c["time_s"] for c in parent["commands"]])):
                raise ValueError("Changed initial conditions, deadlines or control clock")
            results.append(dict(alpha=alpha, phase=phase, origin=origin, run_sha256=bc._digest(run),
                                command_count=len(run["commands"]), **{k:v for k,v in run.items() if k!="commands"}))
        print(case["policy"], case["forearm_delta_m"], alpha, file=sys.stderr, flush=True)
    return {**{k:v for k,v in case.items() if k!="runs"}, "runs":results}


def summarize(cases):
    expected = {(alpha, phase, hz) for alpha in ALPHAS for phase in clock.PHASES for hz in (400, 800)}
    if len({(c["forearm_delta_m"], c["policy"]) for c in cases}) != 4 or len(cases) != 4:
        raise ValueError("Expected four distinct arm and policy pairs")
    for case in cases:
        keys = [(r["alpha"], r["phase"], r["plant_hz"]) for r in case["runs"]]
        if len(keys) != len(expected) or set(keys) != expected:
            raise ValueError("Incomplete or duplicate alpha / phase / plant-rate roster")
    rows = []
    for alpha in ALPHAS:
        trials = [(c,r) for c in cases for r in c["runs"] if r["alpha"] == alpha]
        errors = [(s["error_m"],c["record_id"],c["policy"],r["phase"],r["plant_hz"],s["site"])
                  for c,r in trials for s in r["sites"][1:] if s["error_m"] is not None]
        complete = len(errors) == 2*len(trials) and all(r["failure"] is None for _,r in trials)
        peak = max(errors, default=None)
        rows.append(dict(alpha=alpha, complete=complete, trials=len(trials),
                         both_deadlines_pass=sum(r["passes_all"] for _,r in trials),
                         worst_observed_m=peak[0] if peak else None,
                         worst_witness=dict(zip(("record_id","policy","phase","plant_hz","site"),peak[1:])) if peak else None))
    best = min((r["worst_observed_m"] for r in rows if r["complete"]), default=None)
    return dict(metric="Minimize worst post-start error across four arm/policy cases, three phases and both plant rates; exclude incomplete schedules; retain ties.",
                scores=rows, minimizing_alphas=[r["alpha"] for r in rows if r["complete"] and r["worst_observed_m"] == best])


def study():
    load = base.retime.policy.segments.load
    phase_archive, vel_archive = load(*POSITION_SOURCE), load(*VELOCITY_SOURCE)
    for source in (phase_archive, vel_archive):
        if (source["route_sha256"] != base.retime.SOURCE[1] or source["split"] != "development"
            or (source["control_hz"],source["kp"],source["kd"]) != (base.CONTROL_HZ,base.fb.KP,base.fb.KD)):
            raise ValueError("Source protocol mismatch")
    cases = phase_archive["cases"]
    controls = {(c["record_id"],c["policy"]):c for c in vel_archive["cases"]}
    routes = {r["record_id"]:r for r in load(*base.retime.SOURCE)["records"]}
    with ProcessPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(evaluate, cases, [controls[c["record_id"],c["policy"]] for c in cases],
                                [routes[c["record_id"]] for c in cases]))
    return dict(schema="daedalus.cartesian_feedforward_blend.v1", split="development",
                source_sha256=dict((POSITION_SOURCE, VELOCITY_SOURCE, base.retime.SOURCE)),
                control_hz=base.CONTROL_HZ, kp=base.fb.KP, kd=base.fb.KD, cases=results,
                summary=summarize(results), scope="Sampled phases on one frozen unloaded development route; selection and scoring use identical cases.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
