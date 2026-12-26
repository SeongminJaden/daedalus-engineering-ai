"""Matched physical replay of the sealed parent and diagonal policies on cartridge marks."""
from core.assembly import forward_kinematics

from . import embodiment_cartridge_diagonal_adapter as policy

io, sim, source = policy.io, policy.sim, policy.source
ADAPTER = ("embodiment-cartridge-diagonal-adapter-v1.json",
           "819179c8595027083b3ed1758b252a3e638e77e418bd7b05c8fd78048f42932c")


def requests(report, donor):
    model = report["model"]
    goals = [[(v + d) / 1000 for v, d in zip(policy.FIXTURE["origin_mm"], off, strict=True)]
             for off in policy.FIXTURE["offsets_mm"]]
    if (model["sha256"] != io.digest(model["body"]) or report["fixture"] != policy.FIXTURE or
            model["body"]["parent_sha256"] != donor["model_sha256"] or
            report["release_sha256"] != io.digest(donor["release"]) or
            report["sources"].get(source.NOMINAL[0]) != source.NOMINAL[1] or
            report["spacing_limit_m"] != policy.SPACING or
            report["fixture_sha256"] != io.digest([policy.FIXTURE, goals, model["sha256"], source.NOMINAL, policy.SPACING])):
        raise ValueError("Different policy, task or achieved release")
    for row, goal in zip(report["fresh_authored"], goals, strict=True):
        if row["goal_m"] != goal or row["physical"] is not None:
            raise ValueError("Different mark or unexpected prior outcome")
        if row["parent"] is None:
            if row["adapted"] is not None or not row["status"].startswith("excluded"):
                raise ValueError("Inconsistent excluded request")
        elif (min(row["spacing"].values()) < policy.SPACING or
              policy.extend(model, row["parent"], report["achieved_tool_m"], goal) != row["adapted"]):
            raise ValueError("Changed command or training separation")
    return report["fresh_authored"]


def audit():
    archive = io.pinned(ADAPTER)
    donor = io.pinned(source.NOMINAL)
    rows = requests(archive, donor)
    state = policy.replay.check_release(io.pinned(policy.replay.STATIC), donor)
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(donor["section_mm"]))
    if (geo.properties(arm) != donor["properties"] or
            forward_kinematics(arm, state["q_rad"]).tool_position().tolist() != archive["achieved_tool_m"] or
            donor["rates_hz"] != [32, 256] or donor["payload_kg"] != source.parent.commissioning.loaded.MASS):
        raise ValueError("Unmatched FK, clock, load or geometry")
    protocol = dict(design=donor["identity"], start_sha256=io.digest(state), fixture_sha256=archive["fixture_sha256"],
                    clock_hz=donor["rates_hz"], ticks=16, payload_kg=donor["payload_kg"], caps=donor["caps"],
                    limits=donor["limits"], parent_sha256=donor["model_sha256"], adapted_sha256=archive["model"]["sha256"])
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    executions, trials = {}, []
    for i, row in enumerate(rows):
        modes = {}
        for mode in ("parent", "adapted"):
            action = row[mode]
            attempt = dict(decision=action, execution_key=None, status=row["status"] if action is None else action["status"])
            if action is not None and action["command_m"] is not None:
                key = io.digest([protocol, row["goal_m"], action["command_m"]])
                if key not in executions:
                    physical = sim.rail.edge.execute(arm, state, row["goal_m"], action, stock,
                                                     donor["identity"]["inertia_kg_m2"], donor["limits"])
                    result = source.base.disposition(physical["run"], state, donor["identity"], donor["caps"])
                    executions[key] = dict(goal_m=row["goal_m"], command_m=action["command_m"], ik=physical["ik"],
                                           run=physical["run"], result=result,
                                           status=result["status"] if physical["run"] else physical["status"])
                attempt.update(execution_key=key, status=executions[key]["status"])
            modes[mode] = attempt
        trials.append(dict(mark=i+1, goal_m=row["goal_m"], spacing_m=row["spacing"], modes=modes))
    counts = {}
    for mode in ("parent", "adapted"):
        attempts = [t["modes"][mode] for t in trials]
        keys = [a["execution_key"] for a in attempts if a["execution_key"]]
        counts[mode] = dict(required=len(trials), issued=len(keys), executed=sum(executions[k]["run"] is not None for k in keys),
                            passed=sum(a["status"] == "passed" for a in attempts))
    return dict(schema="daedalus.cartridge_diagonal_replay.v1", sources=dict([ADAPTER, source.NOMINAL, policy.replay.STATIC]),
                protocol=protocol, protocol_sha256=io.digest(protocol), start=state, trials=trials, executions=executions,
                counts=counts, unique_rollouts=sum(e["run"] is not None for e in executions.values()),
                scope="Two independent synthetic trials on a reused command-evaluation fixture; shared commissioning release.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
