"""Static paired evaluation at one synthetic carton rim centerline witness."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_busbar_transfer as prior

BUSBAR = ("embodiment-frame-busbar-transfer-v1.json", "1dc05e9656cd5390786fd4f19a555946e22801993486109029e3c49319e9e036")
# Front lower left corner, front edge width, upright height, +Z standoff.
CORNER_MM = (405, 235, 38)
WIDTH_MM, HEIGHT_MM, STANDOFF_MM = 80, 60, 10


def geometry():
    x, y, z = CORNER_MM
    return dict(family="synthetic folded carton front rim midpoint", frame="robot base",
                corner_mm=CORNER_MM, width_mm=WIDTH_MM, height_mm=HEIGHT_MM,
                standoff_mm=STANDOFF_MM, goal_m=[(x+WIDTH_MM/2)/1000, y/1000, (z+HEIGHT_MM+STANDOFF_MM)/1000])


def evaluate(gate, query, assess):
    if not gate["admitted"]:
        return {label:dict(status="excluded", command_m=None, endpoint=None, dynamic=None)
                for label in ("hull", "radial")}
    outcomes = {}
    cache = {}
    for label, command in query().items():
        if command is None:
            outcomes[label] = dict(status="abstained", command_m=None, endpoint=None, dynamic=None)
            continue
        key = tuple(command)
        if key not in cache:
            cache[key] = assess(command)
        result = cache[key]
        outcomes[label] = dict(status=result["status"], command_m=command, endpoint=result, dynamic=None)
    return outcomes


def report():
    seq, s, io = prior.seq, prior.s, prior.io
    src = seq.prior.static.dowel
    adapter = seq.prior.static.adapter
    refs = (BUSBAR, prior.SOURCE, prior.previous.PREFIX, s.SEQUENCE, s.LOCATOR,
            seq.prior.static.MODEL, seq.prior.replay.source.NOMINAL)
    bus, ceramic, prefix, old, locator, ck, donor = map(io.pinned, refs)
    bc, geo = src.sim.source.radial.bc, src.sim.source.transfer.wall
    arms = {name:geo.section_arm(bc._changed_forearm_length(bc.build_arm(), change),
                                 tuple(donor["section_mm"])) for name, change in src.LENGTHS}
    def tcp(arm, state):
        return forward_kinematics(arm, state["q_rad"]).tool_position().tolist()
    def requests(doc, key):
        return [dict(tool_m=tcp(arms["short"], w["start"]), goal_m=leg["goal_m"])
                for leg in doc["legs"] for w in leg[key].values()]
    add = s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    hist, train, _, _ = s.history.history()
    hist = add(hist, requests(old, "executions"))
    hist = [sorted(set(hist[0]) | {tuple(locator["registration"]["goal_m"])}), hist[1]]
    hist = add(hist, requests(prefix, "runs"))
    run, = ceramic["runs"].values()
    hist = add(hist, [dict(goal_m=ceramic["goal_m"], tool_m=tcp(arms["short"], st))
                      for st in (prefix["initial"], run["start"])])
    lessons, _ = adapter.load(adapter.fmt.ROOT, adapter.TRAIN, "source_teacher_sha256")
    train += lessons
    if (io.digest(hist) != bus["registration"]["history_sha256"]
            or io.digest(train) != bus["registration"]["training_sha256"]
            or ck["model"]["sha256"] != bus["registration"]["model"]
            or io.digest(run["end"]) != bus["registration"]["release_sha256"]["hull"]):
        raise ValueError("Unmatched historical bank, model or short state")
    hist = add(hist,[dict(goal_m=bus["registration"]["goal_m"], tool_m=tcp(arms["short"],run["end"]))])
    observed_lessons, _ = adapter.load(adapter.fmt.ROOT, adapter.TEST, "teacher_sha256")
    hist = add(hist, observed_lessons)
    seed = run["end"]["q_rad"]
    reg = dict(geometry=geometry(), history_sha256=io.digest(hist), training_sha256=io.digest(train),
               sources=dict((*refs, adapter.TRAIN, adapter.TEST)),model=ck["model"]["sha256"], seed_q_rad=seed,
               short_state_sha256=io.digest(run["end"]), payload_kg=donor["payload_kg"], caps=donor["caps"],
               displacement_limit_m=donor["limits"]["displacement_limit_m"], position_tolerance_m=.0001,
               history_distance_m=.020, training_distance_m=.004, ik_iterations_per_seed=70,
               designs={name:geo.properties(arm)["design_sha256"] for name,arm in arms.items()})
    seal = io.digest(reg)
    goal = reg["geometry"]["goal_m"]
    fs = ck["evaluation_frame"]
    rotation, offset = adapter.frame(fs)
    def local(point):
        return 1000*(rotation.T@(np.asarray(point)-offset))
    rows = {}
    for name,arm in arms.items():
        tool = tcp(arm,run["end"])
        props = geo.properties(arm)
        mass = donor["identity"]["mass_kg"] + (props["beam"]["mass_kg"]-donor["properties"]["beam"]["mass_kg"])
        gate = s.admission(goal,tool,hist,train)
        gate["admitted"] = gate["admitted"] and gate["historical_goal_gap_m"] >= reg["history_distance_m"]
        def assess(command):
            ik = bc.solve_position(arm,command,seed,.0001,[4.]*6,70,2700.)
            ep = None
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                stock = src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                ep = src.endpoint(arm,props,stock,ik["retarget_q_rad"],goal,mass,donor)
            return dict(ik=ik, stationary=ep, status="ik_failed" if ep is None else
                        "static_pass" if ep["eligible"] else "static_fail")
        rows[name] = dict(tool_m=tool, modeled_mass_kg=mass, admission=gate,
                          decisions=evaluate(gate,lambda:adapter.predict(ck["model"],local(tool),local(goal),fs),assess))
    return dict(schema="daedalus.frame_carton_rim.v1",registration=reg,registration_sha256=seal,rows=rows,
                scope="One fixed authored fixture point. Reused achieved short seed; same angles prescribed "
                      "on nominal. Synthetic task shares policy and history. No path, carton CAD, contact or dynamics.")


if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
