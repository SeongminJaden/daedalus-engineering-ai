"""One registered position-only IK seed roster at the fixed 110 g encoder datum."""
import json
import math

from . import embodiment_ak70_loaded_task_pair as loaded
from . import embodiment_arch_abstention_postures as roster

SOURCE = ("embodiment-ak70-loaded-task-pair-v1.json",
          "510cda238e060a430cebe61ceb9c06ff98f1c809911a9e65e38bea8bffa3a511")
io = loaded.io


def handoff(doc):
    p = doc["plan"]
    if io.digest(p) != doc["plan_sha256"] or p["payload_kg"] != .110:
        raise ValueError("Changed commissioned protocol")
    state = p["reset"]
    parent = loaded.enc.cam.seq.prior.replay.source.parent
    for name in ("movement", "hold"):
        phase = doc["commissioning"][name]
        loaded.enc.comparison.verify_trace(phase["run"], state)
        gates = parent.commissioning.MOTION_GATES
        if name == "hold":
            gates = (*gates, "terminal_joint", "terminal_speed", "tracking")
        state = parent.phase_handoff(phase["run"], gates, p["caps"], p["design"]["mass_kg"])
        if not state or phase["failures"]:
            raise ValueError("Unqualified release")
    case = doc["tasks"]["encoder"]
    if (doc["release"] != state or case["release_sha256"] != io.digest(state)
            or not case["admission"]["admitted"] or case["command_m"] is None
            or case["status"] != "withheld_static" or case["run"] is not None
            or [k for k,v in case["target_static"]["checks"].items() if not v] != ["holding"]):
        raise ValueError("Different original endpoint or release")
    return state


def choose(rows):
    passing = (r for r in rows if r["status"] == "static_pass" and r["endpoint"]["eligible"]
               and all(r["endpoint"]["checks"].values()))
    best = min(passing, key=lambda r:r["joint_change_rad"], default=None)
    return best["seed"] if best else None


def report():
    doc, nominal = map(io.pinned,(SOURCE, loaded.source.AK70))
    state = handoff(doc)
    p, old = doc["plan"], doc["tasks"]["encoder"]
    dowel = loaded.enc.cam.seq.prior.static.dowel
    geo, bc = dowel.sim.source.transfer.wall, dowel.sim.source.radial.bc
    q0 = state["q_rad"]
    donor_ref = loaded.enc.cam.seq.prior.replay.source.NOMINAL
    donor = io.pinned(donor_ref)
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02), nominal["plan"]["section_mm"])
    props = geo.properties(arm)
    if (p["sources"].get(donor_ref[0]) != donor_ref[1] or p["sources"].get(loaded.source.AK70[0]) != loaded.source.AK70[1]
            or props != nominal["properties"] or nominal["plan"]["design"] != p["design"]
            or p["caps"] != donor["caps"] or p["limits"] != donor["limits"]):
        raise ValueError("Mismatched geometry or gates")
    seeds = [("carried",q0),*roster.seeds(q0)]
    original = old["ik"]
    goal = p["goals_m"]["encoder"]
    plan = dict(source=dict((SOURCE,loaded.source.AK70,donor_ref)), release_sha256=io.digest(state),
                goal_m=goal, command_m=old["command_m"], policy_sha256=p["policy_sha256"], design=p["design"],
                seeds=seeds, caps=p["caps"], limits=p["limits"], payload_kg=p["payload_kg"],
                ik={k:original[k] for k in ("iterations_per_seed","position_tolerance_m","output_limits_nm")},
                selection="Minimum Euclidean joint displacement among endpoint passes; ties use roster order.")
    seal = io.digest(plan)
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    rows = []
    for name,seed in seeds:
        r = dict(seed=name,status="seed_outside_travel",ik=None,endpoint=None,joint_change_rad=None)
        rows.append(r)
        if not arm.within_limits(seed,tol=0):
            continue
        ik = bc.solve_position(arm,old["command_m"],seed,original["position_tolerance_m"],
                               original["output_limits_nm"],original["iterations_per_seed"],2700.)
        r.update(ik=ik,status="ik_failed")
        if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
            continue
        q = ik["retarget_q_rad"]
        ep = dowel.endpoint(arm,props,stock,q,goal,p["design"]["mass_kg"],dict(donor,payload_kg=p["payload_kg"]))
        if name == "carried" and (ik != original or ep != old["target_static"]):
            raise ValueError("Original failed control does not reproduce")
        r.update(endpoint=ep,joint_change_rad=math.dist(q,q0),status="static_pass" if ep["eligible"] else "static_failed")
    if rows[0]["status"] != "static_failed":
        raise ValueError("Original holding failure unavailable")
    return dict(schema="daedalus.ak70_encoder_postures.v1",plan=plan,plan_sha256=seal,rows=rows,selected=choose(rows),
                connection=None, dynamics=None,scope="Static endpoints for the fixed synthetic encoder point. "
                "Tool orientation unconstrained. No path, time, commissioning change or hardware qualification.")


if __name__=="__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
