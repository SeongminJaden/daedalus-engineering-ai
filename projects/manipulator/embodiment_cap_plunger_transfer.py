"""Frozen 150 g indicator assembly on one independently authored cap-plunger datum."""
import math

from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_spacer_disjoint_payload as loaded
from . import embodiment_indicator_intermediate_wall as previous

io, sim, source = previous.io, previous.sim, previous.source
indicator, timing, parent = previous.indicator, previous.timing, previous.parent
NOMINAL = ("embodiment-indicator-intermediate-wall-v1.json", "fadf83d8d836dcd15a3a585644e2911ebf80834bffc84c1ee3c846b9ffb971fb")
LOWER = ("embodiment-indicator-lower-tolerance-v1.json", "d49f810223faefe430ba3b99fd3e967d1819766a97e054d9595562f70d0f7bbc")
LIGHT = ("embodiment-indicator-loaded-comparator-v1.json", "3cda8ac013308ff5e7729f9a1a64ea908dbd67953ee25e11bc618ac180961cf5")
GOAL_MM = (456, 214, 103)
TICKS = 64


def verify_release(nominal):
    state = nominal["release"]
    for phase in nominal["phases"].values():
        run = phase["run"]
        if not phase["released"] or phase["failures"] or io.digest(run["trace"]) != run["trace_sha256"]:
            raise ValueError("Invalid commissioning evidence")
    last = nominal["phases"]["hold"]["run"]["trace"][-1]
    if state != {key: last[key] for key in source.base.STATE}:
        raise ValueError("Changed commissioning handoff")
    return state


def audit():
    station, gate = indicator.station, parent.gate
    refs = (NOMINAL, LOWER, LIGHT, previous.CONTROL, source.NOMINAL, source.parent.PREP,
            timing.choice.CONTROL, indicator.MODEL, indicator.previous.EVALUATION, station.SEQUENCE,
            station.lessons.prior.parent.aspect.PRIOR, station.lessons.EVALUATION, station.lessons.prior.EXCLUDED,
            gate.DRAWER, gate.prior.CABLE, source.base.ADAPTER, parent.replay.guide.dev.replay.ADAPTER,
            station.LESSONS, station.lessons.prior.parent.CALIBRATION)
    (nom, lower, light, heavy, donor, prep, plate, artifact, old, seq, clip, bore,
     excluded, drawer, cable, axial, diag, rotated, cal) = map(io.pinned, refs)
    state = verify_release(nom)
    bc, geo = sim.source.radial.bc, sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(nom["section_mm"]))
    tool = forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
    task = nom["task_protocol"]
    ident = task["identity"]
    if (geo.properties(arm) != nom["properties"] or ident != nom["identity"] or
            tool != nom["result"]["tool_m"] or task["model_sha256"] != artifact["model"]["sha256"] or
            task["payload_kg"] != .150 or nom["task_ticks"] != TICKS):
        raise ValueError("Changed task lineage")
    hist = indicator.previous.history(seq, donor, clip, bore, excluded, drawer, cable)
    append = gate.prior.rack.ferrule.append_history
    if io.digest(hist) != old["protocol"]["history_sha256"]:
        raise ValueError("Changed history")
    hist = append(hist, [dict(goal_m=r["goal_m"], tool_m=b["leg"]["tool_m"])
                        for b in old["results"] for r in old["protocol"]["roster"]])
    _, _, _, trained, face = sim.focus.gasket.sealed_inputs()
    docs = {k: io.pinned((k, v)) for k, v in face["sources"].items()}
    train = (trained["train_rows"] + axial["model"]["body"]["synthetic_equivalents"] +
             diag["model"]["body"]["added"] + cable["training_rows"] + cal["training"] +
             clip["training"] + rotated["training"] + artifact["training"])
    if io.digest(hist) != plate["protocol"]["history_sha256"] or io.digest(train) != plate["protocol"]["training_sha256"]:
        raise ValueError("Changed history or training")
    hist = append(hist, [dict(goal_m=r["goal_m"], tool_m=b["tool_m"])
                        for b in plate["branches"] for r in plate["protocol"]["roster"]] +
                  [dict(goal_m=task["goal_m"], tool_m=r["tool_m"])
                   for r in (nom["result"], light["result"], lower["result"], heavy["task"])])
    goal = [v / 1000 for v in GOAL_MM]
    protocol = dict(family="cap-presence plunger centre", goal_m=goal, frame="arm base", ticks=TICKS,
                    payload_kg=task["payload_kg"], rates_hz=[32,256], caps=task["caps"], limits=task["limits"],
                    identity=ident, model_sha256=task["model_sha256"], release_sha256=io.digest(state),
                    history_sha256=io.digest(hist), training_sha256=io.digest(train), sources=dict(refs),
                    split="one authored synthetic evaluation goal; shared commissioning; no fit or replacement")
    seal = io.digest(protocol)
    spacing, = gate.prior.rack.separation([goal], hist, train)
    delta = [g-t for g,t in zip(goal,tool,strict=True)]
    gap = min(math.dist(delta, row["delta_m"]) for row in train)
    try:
        sim.axis.edge.reject_overlap(goal,tool,hist)
        overlap = False
    except ValueError:
        overlap = True
    status = "excluded"
    action = base = ik = forecast = run = None
    if spacing["eligible"] and gap >= .004 and not overlap:
        base = station.lessons.prior.parent.query(docs, trained, axial["model"], diag["model"], cable["model"], tool, goal)
        action = indicator.previous.infer(artifact["model"], base, tool, goal)
        status = action["status"]
        if action["command_m"] is not None:
            ik = bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
            status = "ik_failed"
            if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                end = ik["retarget_q_rad"]
                forecast = timing.forecast(arm,state,end,ident,task["caps"],task["limits"],.150,TICKS)
                status = "forecast_withheld"
                if forecast["allow"]:
                    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                    run = loaded.movement(arm,arm,stock,state,end,goal,TICKS,ident["inertia_kg_m2"],prep,mass=.150)
                    if any(run["trace"][0][k] != v for k,v in state.items()):
                        raise ValueError("Changed simulation initial state")
                    status = action["status"]
    assessment = parent.replay.guide.mark(goal,status,forecast,run,dict(donor,identity=ident,release=state))
    return dict(schema="daedalus.cap_plunger_transfer.v1", protocol=protocol,protocol_sha256=seal,
                tool_m=tool, delta_m=delta, spacing=spacing, training_delta_gap_m=gap, historical_overlap=overlap,
                status=status, baseline=base,action=action,ik=ik,forecast=forecast,assessment=assessment,run=run)


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
