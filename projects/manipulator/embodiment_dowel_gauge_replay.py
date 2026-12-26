"""Two independent frozen-policy queries from the selected arm's achieved release."""
import math

from core.assembly import forward_kinematics
from . import embodiment_dowel_gauge_retarget as static


io, sim = static.io, static.sim
source = static.source
STATIC = ("embodiment-dowel-gauge-retarget-v1.json",
          "4a3cbca8f85693ff867ac88691f7eade4222679a88f7400dc1cb081b20723066")


def check_release(record, donor):
    state = donor["release"]
    hold = donor["commissioning"]["hold"]
    if (not state or not all(hold["checks"].values()) or io.digest(hold["trace"]) != hold["trace_sha256"]
            or any(hold["trace"][-1][k] != v for k, v in state.items())
            or io.digest(state) != record["release_sha256"] or state["q_rad"] != record["seed_rad"]):
        raise ValueError("Different commissioning or static IK seed")
    return state


def audit():
    record = io.pinned(STATIC)
    donor = io.pinned(source.NOMINAL)
    adapter = io.pinned(source.base.ADAPTER)
    fixture = io.pinned(source.base.adapter.EVALUATION)
    state = check_release(record, donor)
    selected, = [c for c in record["cases"] if c["length_case"] == "short"]
    if (record["eligible_retargeted_lengths"] != ["short"] or selected["design_sha256"] != donor["identity"]["arm_sha256"]
            or selected["modeled_mass_kg"] != donor["identity"]["mass_kg"] or record["caps"] != donor["caps"]
            or record["payload_kg"] != donor["payload_kg"] or donor["payload_kg"] != source.parent.commissioning.loaded.MASS
            or record["source_sha256"][source.NOMINAL[0]] != source.NOMINAL[1]
            or donor["model_sha256"] != adapter["model"]["sha256"] or donor["rates_hz"] != [32, 256]):
        raise ValueError("Incompatible design selection, load, policy or clock")
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k: io.pinned((k, v)) for k, v in face["sources"].items()}
    bank = source.parent.prior.exclusion_bank(docs, matched, trained, face, fixture)
    if io.digest(bank) != record["history_sha256"] or io.digest(trained["model"]) != adapter["model"]["body"]["parent_sha256"]:
        raise ValueError("Changed history or parent policy")
    # The earlier light-guide episode is also prior evaluation for these two queries.
    old = sim.axis.edge.exclusions([dict(goal_m=leg["goal_m"], tool_m=leg["tool_m"]) for leg in donor["legs"]])
    bank = [sorted(set(a).union(b)) for a, b in zip(bank, old, strict=True)]
    bc, geometry = sim.source.radial.bc, sim.source.transfer.wall
    arm = geometry.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(donor["section_mm"]))
    if geometry.properties(arm) != donor["properties"] or forward_kinematics(arm, state["q_rad"]).tool_position().tolist() != selected["seed_tcp_m"]:
        raise ValueError("Different achieved start geometry")
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    protocol = dict(task_seal=record["task_seal"], design_sha256=selected["design_sha256"],
                    release_sha256=record["release_sha256"], model_sha256=donor["model_sha256"],
                    history_sha256=io.digest(bank), clock_hz=donor["rates_hz"], ticks_per_trial=16,
                    goals_m=record["goals_m"], caps=donor["caps"], limits=donor["limits"], payload_kg=donor["payload_kg"])
    seal = io.digest(protocol)
    trials = []
    for mark, goal in zip(selected["rows"], record["goals_m"], strict=True):
        if goal != mark["goal_m"] or not mark["retargeted"]["eligible"]:
            raise ValueError("Different static endpoint")
        leg = source.parent.attempt(arm, stock, state, goal, adapter["model"], docs, trained, bank, donor["identity"], donor)
        command = (leg["decision"] or {}).get("command_m")
        trials.append(dict(mark=mark["mark"], static_ik_error_m=mark["retargeted"]["error_m"],
                           command_error_m=math.dist(command, goal) if command is not None else None, outcome=leg))
    return dict(schema="daedalus.dowel_gauge_replay.v1", sources=dict([STATIC, source.NOMINAL,
                source.base.ADAPTER, source.base.adapter.EVALUATION]), protocol=protocol, protocol_sha256=seal,
                trials=trials, counts=dict(required=len(trials), issued=sum(t["command_error_m"] is not None for t in trials),
                                          executed=sum(t["outcome"]["run"] is not None for t in trials),
                                          passed=sum(t["outcome"]["status"] == "passed" for t in trials)),
                scope="Reused synthetic fixture; two isolated 0.5 s trials with identical achieved q/qd/reference. "
                "Reached static IK poses are comparisons only. No contact, ordered route or hardware assessment.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
