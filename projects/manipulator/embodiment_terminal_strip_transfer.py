"""Transfer a frozen cartridge section decision to two independent terminal-strip pads."""
import math

from core.assembly import forward_kinematics
import numpy as np

from . import embodiment_cartridge_section_choice as dev

io, sim, source = dev.io, dev.sim, dev.source
CHOICE = ("embodiment-cartridge-section-choice-v1.json",
          "245b3f2c3f7d68b31743b6d24530a4a8bbc17681b46a82f040f51e75fcd5dc8e")
FIXTURE = dict(family="two_pad_terminal_strip", origin_mm=[451,186,33], pitch_mm=[0,14,0],
               frame="robot_base", marks=2, role="new synthetic fixture for frozen development choice")


def freeze(record):
    choice = dev.choose(record["cases"], record["goals_m"])
    if not choice or choice != record["selected"]:
        raise ValueError("Changed or absent development choice")
    goals = [[(v+i*p)/1000 for v,p in zip(FIXTURE["origin_mm"], FIXTURE["pitch_mm"], strict=True)]
             for i in range(FIXTURE["marks"])]
    protocol = dict(fixture=FIXTURE, goals_m=goals, choice=choice, selection_source=CHOICE,
                    model_sha256=record["model_sha256"], caps=record["caps"], limits=record["limits"],
                    clock_hz=record["clock_hz"], ticks=record["ticks"], payload_kg=record["payload_kg"],
                    releases={k:v["release_sha256"] for k,v in record["cases"].items()})
    return dict(body=protocol, sha256=io.digest(protocol))


def audit():
    development = io.pinned(CHOICE)
    seal = freeze(development)
    p = seal["body"]
    nominal, aspect, adapter = map(io.pinned, (source.NOMINAL, dev.ASPECT, dev.replay.ADAPTER))
    axial = io.pinned(source.base.ADAPTER)["model"]
    dowel = io.pinned(dev.replay.policy.DOWEL)
    _, _, matched, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k:io.pinned((k,v)) for k,v in face["sources"].items()}
    original = io.pinned(source.base.adapter.EVALUATION)
    bank = source.parent.prior.exclusion_bank(docs, matched, trained, face, original)
    prior = [dict(goal_m=l["goal_m"], tool_m=l["tool_m"]) for l in nominal["legs"] + [r["outcome"] for r in dowel["trials"]]]
    def add(bank, history):
        extra = sim.axis.edge.exclusions(history)
        return [sorted(set(a).union(b)) for a,b in zip(bank, extra, strict=True)]
    bank = add(bank, prior)
    if (io.digest(bank) != adapter["history_sha256"] or adapter["model"]["sha256"] != p["model_sha256"] or
        io.digest(adapter["model"]["body"]) != p["model_sha256"] or
        adapter["model"]["body"]["parent_sha256"] != axial["sha256"] or
        io.digest(trained["model"]) != axial["body"]["parent_sha256"]):
        raise ValueError("Changed development exclusions or policy")
    samples = trained["train_rows"] + axial["body"]["synthetic_equivalents"] + adapter["model"]["body"]["added"]
    plants = {}
    old_marks = []
    for name, donor in (("40x80x3.56", nominal), ("50x70x3.5", aspect)):
        state = donor["release"]
        identity = donor["identity"]
        if (development["cases"][name]["identity"] != identity or io.digest(state) != p["releases"][name] or
                donor["caps"] != p["caps"] or donor["limits"] != p["limits"] or
                donor["rates_hz"] != p["clock_hz"] or p["ticks"] != 16 or
                p["payload_kg"] != donor["payload_kg"] or donor["payload_kg"] != source.parent.commissioning.loaded.MASS):
            raise ValueError("Different commissioning, caps, design or clocks")
        bc = sim.source.radial.bc
        geo = sim.source.transfer.wall
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
        if geo.properties(arm) != donor["properties"]:
            raise ValueError("Different plant geometry")
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        plants[name] = (arm, state, tool, identity)
        old_marks.extend(dict(goal_m=g, tool_m=tool) for g in development["goals_m"])
    bank = add(bank, old_marks)
    cases = {}
    for name,(arm,state,tool,identity) in plants.items():
        stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        trials = []
        for goal in p["goals_m"]:
            delta = np.subtract(goal, tool)
            gaps = {k:min(math.dist(val,r[k]) for r in samples) for k,val in (("goal_m",goal),("delta_m",delta))}
            leg = dict(goal_m=goal, spacing_m=gaps, decision=None, ik=None, run=None, result=None)
            try:
                sim.axis.edge.reject_overlap(goal,tool,bank)
            except ValueError:
                leg["status"] = "excluded_history"
            else:
                if min(gaps.values()) < dev.replay.policy.SPACING:
                    leg["status"] = "excluded_training"
                else:
                    # The frozen parent can already execute an issued command. Run the extension
                    # only for a true abstention, preserving the same state and goal.
                    parent = source.parent.attempt(arm,stock,state,goal,axial,docs,trained,bank,identity,p)
                    leg.update(parent, spacing_m=gaps)
                    old = parent["decision"]
                    if old and old["status"] == "abstained":
                        decision = dev.replay.policy.extend(adapter["model"],old,tool,goal)
                        execution = sim.rail.edge.execute(arm,state,goal,decision,stock,identity["inertia_kg_m2"],p["limits"])
                        verdict = source.base.disposition(execution["run"],state,identity,p["caps"])
                        leg.update(execution, result=verdict, status=verdict["status"] if execution["run"] else execution["status"])
            trials.append(leg)
        cases[name] = dict(identity=identity, start=state, achieved_tool_m=tool, trials=trials,
                           passed=sum(l["status"] == "passed" for l in trials), required=len(trials))
    score = cases[p["choice"]]
    return dict(schema="daedalus.terminal_strip_section_transfer.v1", protocol=seal, cases=cases,
                sources=dict([CHOICE, source.NOMINAL, dev.ASPECT, dev.replay.ADAPTER, dev.replay.policy.DOWEL]),
                historical_bank_sha256=io.digest(bank), selected_passed=score["passed"] == score["required"],
                scope="New authored fixture under frozen cartridge choice; independent resets to each achieved release. "
                      "Sampled synthetic motion, without contact or electrical sensing.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()), end="")
