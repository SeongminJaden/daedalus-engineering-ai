"""One point-to-point return from each segmented indexing endpoint to its station."""
import json
import math

from . import embodiment_annular_arc_replay as arc
from . import embodiment_annular_reference_work as work


prior, io = arc.prior, arc.fmt
ARC = ("embodiment-annular-arc-replay-v1.json",
       "81afe0cd0d95bb988ab609763ee944aa599dc7c085882dbda29640bfdb3ba333")
TICKS = 64


def start_state(case, release):
    if not case["completed"] or len(case["segments"]) != 4:
        raise ValueError("Segmented indexing incomplete")
    state = release
    if state != case["start"]:
        raise ValueError("Wrong indexing release")
    for seg in case["segments"]:
        if seg["status"] != "passed" or set(seg["checks"]) != arc.arms.loaded.choice.panel.GATES or not all(seg["checks"].values()):
            raise ValueError("Failed predecessor")
        run = seg["run"]
        arc.arms.loaded.enc.comparison.verify_trace(run, state)
        state = {k: run["trace"][-1][k] for k in state}
    if state != case["terminal_state"]:
        raise ValueError("Wrong terminal handoff")
    return state


def report(root=io.ROOT):
    ring = io.read(root, *ARC)
    station = io.read(root, *arc.SOURCE)
    static = io.read(root, *prior.SOURCE)
    p = station["plan"]
    if ring["plan"]["parent_plan_sha256"] != station["plan_sha256"] or p["payload_kg"] != .110:
        raise ValueError("Wrong ring source")
    arms = arc.arms
    enc = arms.loaded.enc
    src, dowel = enc.cam.seq.prior.replay.source, enc.cam.seq.prior.static.dowel
    nominal, prep = map(arms.io.pinned, (arms.loaded.source.AK70, src.parent.PREP))
    geo, bc = dowel.sim.source.transfer.wall, dowel.sim.source.radial.bc
    original = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), nominal["plan"]["section_mm"])
    short, _, _ = arms.short.intervention.design_pair(geo, bc, nominal)
    selected = prior.first_common(static["cases"])
    cases = {}
    goal = None
    for name, arm, request in zip(prior.NAMES, (original, short), selected, strict=True):
        prior_case = station["cases"][name]
        release = prior_case["station_release"]
        case = ring["cases"][name]
        start = start_state(case, release)
        d = static["cases"][name]
        design = d["design"]
        witness = d["start_witnesses"][request["start_id"]]
        target = release["reference_q_rad"]
        if (design["arm_sha256"] != geo.properties(arm)["design_sha256"]
                or witness["status"] != "static_pass" or not all(witness["static"]["checks"].values())
                or math.dist(target, witness["ik"]["retarget_q_rad"]) > 1e-12
                or (goal is not None and goal != witness["world_xyz_m"]) or prep["limits"] != p["limits"]):
            raise ValueError("Changed return target, arm or gates")
        goal = witness["world_xyz_m"]
        stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run = enc.route.drain.loaded.timed.prior.mass_plant.movement(
            arm, arm, stock, start, target, goal, TICKS, design["inertia_kg_m2"], prep, mass=p["payload_kg"])
        enc.comparison.verify_trace(run, start)
        checks = {k:v for k,v in run["checks"].items() if k not in ("terminal_joint", "terminal_speed")}
        checks.update(mass=design["mass_kg"]<=p["caps"]["mass_kg"],
                      torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                      stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
        end = run["trace"][-1]
        if set(checks) != arms.loaded.choice.panel.GATES or (checks["completed"] and
                (end["tick"] != TICKS or math.dist(end["reference_q_rad"], target) > 1e-12)):
            raise ValueError("Invalid return witness")
        metrics = work.summarize(run["trace"], run["trace_sha256"]) if checks["completed"] else None
        cases[name] = dict(design=design, start=start, target_q_rad=target, station_release=release,
                           predecessor_trace_sha256=case["segments"][-1]["run"]["trace_sha256"],
                           checks=checks, passed=all(checks.values()), run=run, duty=metrics,
                           original_station_state_reproduced=all(end[k]==release[k] for k in release),
                           station_state_max_abs_difference={k:max(abs(x-y) for x,y in zip(end[k],release[k]))
                                                            for k in release} if checks["completed"] else None)
    return dict(schema="daedalus.annular-return.v1", sources=dict([ARC, arc.SOURCE, prior.SOURCE,src.parent.PREP,arms.loaded.source.AK70]),
                goal_m=goal,ticks=TICKS, rates_hz=p["rates_hz"], payload_kg=p["payload_kg"], caps=p["caps"],
                limits=p["limits"], cases=cases, scope="Point-to-point joint quintic to the original station reference "
                "from achieved segmented indexing posture, velocity and reference. No reverse arc requirement, "
                "policy query, reset, arbor transfer, successor or thermal qualification.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
