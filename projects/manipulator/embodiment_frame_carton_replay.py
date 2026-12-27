"""Replay the single admitted radial carton command from the prior ceramic handoff."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_axis_curriculum as curriculum

fixture = curriculum.fixture
seq, io = fixture.prior.seq, fixture.prior.io
ADAPTED = ("embodiment-frame-axis-curriculum-v1.json",
           "aa5c5a12177254d02e845dbcdb454e3bc09ed5cb33e639e722aa55a01cf00dea")


def qualified_start(prefix, ceramic, donor, reg):
    predecessor = fixture.prior.previous.releases(prefix,donor)["radial"]
    decision = ceramic["decisions"]["radial"]
    if decision["status"] != "passed" or decision["predecessors"] != predecessor["traces"]:
        raise ValueError("Missing achieved predecessor")
    witness = ceramic["runs"][decision["execution"]]
    checks, end = seq.handoff(witness["run"],predecessor["state"],donor["identity"],donor["caps"])
    if (end is None or end != witness["end"] or witness["start"] != predecessor["state"]
            or witness["checks"] != checks or io.digest(end) != reg["short_state_sha256"]
            or end["q_rad"] != reg["seed_q_rad"]):
        raise ValueError("Unverified carton handoff")
    return end, [*predecessor["traces"], witness["run"]["trace_sha256"]]


def report():
    refs = (ADAPTED,curriculum.audit.CARTON,fixture.prior.SOURCE,fixture.prior.previous.PREFIX,
            seq.prior.replay.source.NOMINAL,seq.prior.replay.source.parent.PREP)
    adapted, carton, ceramic, prefix, donor, prep = map(io.pinned,refs)
    reg = carton["registration"]
    model = adapted["model"]
    if (io.digest(reg) != adapted["evaluation_registration_sha256"] or io.digest(model["body"]) != model["sha256"]
            or model["body"]["parent_sha256"] != reg["model"] or reg["caps"] != donor["caps"]
            or reg["payload_kg"] != seq.selection.timing.loaded.MASS or donor["limits"] != prep["limits"]
            or ceramic["ticks"] != [24,24,24] or prefix["rates_hz"] != [32,256]
            or prefix["initial"] != donor["release"] or prefix["design"] != donor["identity"]):
        raise ValueError("Different policy, plant or clock")
    start, traces = qualified_start(prefix,ceramic,donor,reg)
    bc,geo = seq.prior.static.dowel.sim.source.radial.bc,seq.prior.static.dowel.sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    tool = forward_kinematics(arm,start["q_rad"]).tool_position().tolist()
    if geo.properties(arm) != donor["properties"] or tool != carton["rows"]["short"]["tool_m"]:
        raise ValueError("Different short-arm geometry or achieved TCP")
    frame = curriculum.adapter.TEST_FRAME
    rot, off = curriculum.adapter.frame(frame)
    goal = reg["geometry"]["goal_m"]
    commands = curriculum.adapter.predict(model,1000*(rot.T@(np.array(tool)-off)),1000*(rot.T@(np.array(goal)-off)),frame)
    decisions = {}
    for name,case in adapted["rows"].items():
        if not case["eligible"]:
            raise ValueError("Changed evaluation admission")
        decisions[name] = {}
        for policy in ("frozen","adapted"):
            for method, entry in case[policy].items():
                status = entry["status"]
                decisions[name][policy+"_"+method] = dict(status=status,execution=None)
                if name=="short" and policy=="adapted" and entry["command_m"] != commands[method]:
                    raise ValueError("Different adapted action")
                if status=="static_pass" and (name,policy,method)!=("short","adapted","radial"):
                    raise ValueError("Different eligible roster")
    nominal = adapted["rows"]["nominal"]["adapted"]["radial"]["endpoint"]["stationary"]["checks"]
    radial = adapted["rows"]["short"]["adapted"]["radial"]
    if radial["status"]!="static_pass" or not all(radial["endpoint"]["stationary"]["checks"].values()) or nominal["mass"]:
        raise ValueError("Static comparison changed")
    target = radial["endpoint"]["ik"]["retarget_q_rad"]
    stock = seq.prior.static.dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    run = seq.selection.timing.movement(arm,stock,start,target,goal,24,donor["identity"]["inertia_kg_m2"],prep)
    checks,end = seq.handoff(run,start,donor["identity"],donor["caps"])
    decisions["short"]["adapted_radial"] = dict(status="passed" if end else "failed",execution=run["trace_sha256"])
    return dict(schema="daedalus.frame_carton_replay.v1",sources=dict(refs),model=model["sha256"],design=donor["identity"],
                payload_kg=reg["payload_kg"],caps=reg["caps"],limits=prep["limits"],rates_hz=prefix["rates_hz"],
                ticks=24,start=start,predecessor_traces=traces,command_m=commands["radial"],goal_m=goal,
                decisions=decisions,nominal_static_checks=nominal,run=run,checks=checks,qualified_end=end,
                scope="Synthetic reused carton. Adapted radial query at actual short ceramic terminal q, qdot "
                      "and reference. Frozen and hull abstentions retained. Nominal mass fails statically; "
                      "no nominal rollout. Sampled stock, no carton contact or hardware.")


if __name__=="__main__":
    print(json.dumps(report(),indent=2,sort_keys=True,allow_nan=False))
