"""Minimum-mass choice over two independently commissioned cartridge arm sections."""
import math
from core.assembly import forward_kinematics
import numpy as np
from . import embodiment_cartridge_diagonal_replay as replay

io, sim, source = replay.io, replay.sim, replay.source
CONTROL = ("embodiment-cartridge-diagonal-replay-v1.json",
           "681becd878a0b73e9e111947551789fb9b149315c7fe28f439cd60e293e9070a")
ASPECT = ("embodiment-light-guide-aspect-v1.json",
          "f23d48b46bb90f38f06e160f53739552a72f60aec15d301ac1b1e71839dfcb69")


def choose(cases, goals):
    eligible = []
    for name, case in cases.items():
        if ([leg["goal_m"] for leg in case["legs"]] == goals and case["release_sha256"] and
                all(leg["status"] == "passed" and leg["trace_sha256"] for leg in case["legs"])):
            eligible.append(name)
    return min(eligible, key=lambda name: (cases[name]["identity"]["mass_kg"], name), default=None)


def outcome(state, goal, action, run, identity, caps, status):
    if run is None:
        return dict(goal_m=goal, decision=action, status=status, trace_sha256=None, metrics=None)
    verdict = source.base.disposition(run, state, identity, caps)
    return dict(goal_m=goal, decision=action, status=verdict["status"], trace_sha256=run["trace_sha256"],
                metrics=source.parent.prior.previous.conditional.summary(run, verdict, identity["mass_kg"]))


def audit():
    control, candidate, policy = map(io.pinned, (CONTROL, ASPECT, replay.ADAPTER))
    nominal = io.pinned(source.NOMINAL)
    replay.requests(policy, nominal)
    protocol = control["protocol"]
    check = io.digest(protocol) == control["protocol_sha256"]
    if (not check or protocol["fixture_sha256"] != policy["fixture_sha256"] or
            protocol["adapted_sha256"] != policy["model"]["sha256"] or
            protocol["parent_sha256"] != candidate["model_sha256"] or
            protocol["payload_kg"] != candidate["payload_kg"] or protocol["payload_kg"] != source.parent.commissioning.loaded.MASS or
            protocol["caps"] != candidate["caps"] or protocol["limits"] != candidate["limits"] or
            protocol["clock_hz"] != candidate["rates_hz"] or protocol["ticks"] != 16 or
            any(protocol["design"][k] != candidate["identity"][k] for k in ("drive", "inertia_kg_m2")) or
            control["start"] != nominal["release"] or protocol["design"] != nominal["identity"]):
        raise ValueError("Incompatible sealed policies, plant conditions, release or task")
    goals = [row["goal_m"] for row in policy["fresh_authored"]]
    baseline = []
    for trial, goal in zip(control["trials"], goals, strict=True):
        row = trial["modes"]["adapted"]
        e = control["executions"].get(row["execution_key"])
        if trial["goal_m"] != goal or (e and row["execution_key"] != io.digest([protocol, goal, row["decision"]["command_m"]])):
            raise ValueError("Different reference trial")
        baseline.append(outcome(control["start"], goal, row["decision"], e["run"] if e else None,
                                protocol["design"], protocol["caps"], row["status"]))
    folded = {k:nominal["commissioning"]["movement"]["trace"][0][k] for k in source.base.STATE}
    state = folded
    for name in ("movement", "hold"):
        phase = candidate["commissioning"][name]
        if state is None or phase is None:
            state = None
            break
        if (any(phase["trace"][0][k] != state[k] for k in state) or
            phase["source_reference_sha256"] != nominal["commissioning"][name]["source_reference_sha256"]):
            raise ValueError("Different commissioning trajectory or boundary")
        gates = source.parent.commissioning.MOTION_GATES
        if name == "hold":
            gates = (*gates, "tracking", "terminal_joint", "terminal_speed")
        state = source.parent.phase_handoff(phase,gates,protocol["caps"],candidate["identity"]["mass_kg"])
    if state != candidate["release"]:
        raise ValueError("Inconsistent candidate release")
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(candidate["section_mm"]))
    if geo.properties(arm) != candidate["properties"] or candidate["properties"]["design_sha256"] != candidate["identity"]["arm_sha256"]:
        raise ValueError("Wrong candidate plant")
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k, v)) for k,v in face["sources"].items()}
    axial = io.pinned(source.base.ADAPTER)["model"]
    fixture = io.pinned(source.base.adapter.EVALUATION)
    dowel = io.pinned(replay.policy.DOWEL)
    bank = source.parent.prior.exclusion_bank(docs, matched, trained, face, fixture)
    history = nominal["legs"] + [row["outcome"] for row in dowel["trials"]]
    extra = sim.axis.edge.exclusions([dict(goal_m=l["goal_m"], tool_m=l["tool_m"]) for l in history])
    bank = [sorted(set(a).union(b)) for a,b in zip(bank,extra,strict=True)]
    if io.digest(bank) != policy["history_sha256"] or io.digest(trained["model"]) != axial["body"]["parent_sha256"]:
        raise ValueError("Changed historical exclusions or training lineage")
    samples = trained["train_rows"] + axial["body"]["synthetic_equivalents"] + policy["model"]["body"]["added"]
    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    results, runs = [], {}
    for goal in goals:
        action = run = None
        status = "blocked_commissioning"
        spacing = None
        if state is not None:
            tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
            delta = np.subtract(goal,tool)
            spacing = {k:min(math.dist(p,r[k]) for r in samples) for k,p in (("goal_m",goal),("delta_m",delta))}
            try:
                sim.axis.edge.reject_overlap(goal,tool,bank)
                if min(spacing.values()) < replay.policy.SPACING:
                    raise ValueError("excluded_training")
            except ValueError as exc:
                status = str(exc)
            else:
                old = sim.axis.learned.adapter.infer(docs[sim.source.radial.ARCHIVE.name]["model"],
                              docs["embodiment-radial-lateral-adaptation-v1.json"]["adapted_model"],tool,goal)
                octant = sim.axis.learned.infer(old,docs[sim.axis.learned.ARCHIVE.name]["model"],tool,goal)
                axis = sim.axis.learned.infer(octant,docs[sim.axis.ARCHIVE.name]["model"],tool,goal)
                if axis is not octant and axis["command_m"] is not None:
                    axis = dict(axis,branch="axis_augmented_linear")
                parent = source.base.adapter.query(axial,sim.cube.extend(axis,trained["model"],tool,goal),tool,goal,replay.policy.SPACING)
                action = replay.policy.extend(policy["model"],parent,tool,goal)
                execution = sim.rail.edge.execute(arm,state,goal,action,stock,candidate["identity"]["inertia_kg_m2"],protocol["limits"])
                run, status = execution["run"], execution["status"]
                if run:
                    runs[run["trace_sha256"]] = execution
        row = outcome(state,goal,action,run,candidate["identity"],protocol["caps"],status)
        results.append(dict(row, spacing_m=spacing))
    cases = {"40x80x3.56":dict(identity=protocol["design"],release_sha256=io.digest(control["start"]),legs=baseline),
             "50x70x3.5":dict(identity=candidate["identity"],release_sha256=io.digest(state) if state else None,legs=results)}
    return dict(schema="daedalus.cartridge_section_choice.v1",sources=dict([CONTROL,ASPECT,replay.ADAPTER,source.NOMINAL]),
                fixture_sha256=policy["fixture_sha256"],model_sha256=policy["model"]["sha256"],goals_m=goals,
                caps=protocol["caps"],limits=protocol["limits"],clock_hz=protocol["clock_hz"],ticks=16,payload_kg=protocol["payload_kg"],
                candidate_release=state,candidate_runs=runs,cases=cases,selected=choose(cases,goals),
                objective="Lowest modeled mass among sections passing both independent marks; ties by section ID.",
                scope="Two simulated design choices on reused fixture. Each uses its own achieved commissioning state.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
