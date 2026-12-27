"""Retrospective drain-collar command comparison from one verified label-roll endpoint."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_loaded_commission
from . import embodiment_frame_label_drain_handoff as route
from . import embodiment_frozen_cartesian_regression as learned

CONTROL = ("embodiment-frame-label-drain-handoff-v1.json",
           "e57b82887d93c9f47006819318d6d78ae107c4420c8190fdd6c527545dfbe75f")
MODEL = ("embodiment-frozen-cartesian-regression-v1.json",
         "6dc703d21e931ba1eeeef9a97d7c9c96a7e9860401fb56187b072868d9687e0e")
io = route.io


def verify_trace(run, state):
    trace = run["trace"]
    if io.digest(trace) != run["trace_sha256"] or any(trace[0][k] != v for k, v in state.items()):
        raise ValueError("Trace or achieved start mismatch")


def report():
    src = route.seq.prior.replay.source
    refs = (CONTROL, MODEL, route.drain.RELEASE, src.NOMINAL, src.parent.PREP)
    control, frozen, label, donor, prep = map(io.pinned, refs)
    p = control["registration"]
    state = route.achieved(label)
    verify_trace(control["run"], state)
    rows, _, base = learned.training(learned.fmt.ROOT)
    model = frozen["model"]
    if (state != control["start"] or io.digest(state) != p["start_sha256"]
            or io.digest(p) != control["registration_sha256"] or p["predecessor_trace"] != label["run"]["trace_sha256"]
            or model["body"]["train_sha256"] != io.digest(rows) or base["sha256"] != p["model_sha256"]
            or p["design"] != donor["identity"] or p["limits"] != prep["limits"]
            or (p["payload_kg"], p["ticks"], p["rates_hz"]) != (.150, 64, [32, 256])
            or not control["admission"]["admitted"] or control["status"] != "passed"):
        raise ValueError("Different model, task, start or limits")
    dowel = route.seq.prior.static.dowel
    geo, bc = dowel.sim.source.transfer.wall, dowel.sim.source.radial.bc
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(), -.02), tuple(donor["section_mm"]))
    props = geo.properties(arm)
    tool = forward_kinematics(arm, state["q_rad"]).tool_position()
    goal = p["goal_m"]
    if tool.tolist() != control["tool_m"] or props != donor["properties"]:
        raise ValueError("Different geometry or tool")
    result = learned.score(model, base, rows, dict(tool_m=tool.tolist(), goal_m=goal, label_m=np.subtract(goal, tool).tolist()))
    radial = (tool + result["command_delta_m"]["radial"]).tolist()
    if not np.allclose(radial, control["actions"]["radial"], rtol=0, atol=1e-14):
        raise ValueError("Archived radial command mismatch")
    ref = control["run"]
    out = dict(schema="daedalus.learned_drain_replay.v1", sources=dict(refs), model_sha256=model["sha256"],
               registration=p, registration_sha256=control["registration_sha256"], achieved_state=state,
               scope="Reused synthetic drain-collar task. Same achieved predecessor; no independent holdout.",
               comparison=result, historical_admission=control["admission"], goal_m=goal,
               radial=dict(command_m=control["actions"]["radial"], checks=control["checks"], status=control["status"],
                           metrics={k:ref[k] for k in ("peak_requested_nm","stress_pa","min_gap_mm","displacement_m")},
                           terminal_tracking_error_m=ref["trace"][-1]["error_m"],
                           trace_sha256=ref["trace_sha256"]), command_m=None, status="abstained", run=None, checks=None)
    delta = result["command_delta_m"]["regression"]
    if delta is None:
        return out
    cmd = (tool + delta).tolist()
    ik = bc.solve_position(arm, cmd, state["q_rad"], .0001, [4.]*6, 70, 2700.)
    out.update(command_m=cmd, ik=ik, status="ik_failed")
    if ik["position_status"] != "reached" or not ik["within_joint_limits"]:
        return out
    q = ik["retarget_q_rad"]
    stock = dowel.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    for key, pose, target in (("start_static",state["q_rad"],tool), ("target_static",q,goal)):
        out[key] = dowel.endpoint(arm, props, stock, pose, target, donor["identity"]["mass_kg"], dict(donor,payload_kg=.150))
    out.update(command_ik_error_m=math.dist(cmd,out["target_static"]["tcp_m"]), status="withheld_static")
    if not (out["start_static"]["eligible"] and out["target_static"]["eligible"]):
        return out
    run = route.drain.loaded.timed.prior.mass_plant.movement(
        arm, arm, stock, state, q, goal, 64, p["design"]["inertia_kg_m2"], prep, mass=.150)
    verify_trace(run, state)
    checks = {k:v for k,v in run["checks"].items() if k not in ("terminal_speed","terminal_joint")}
    checks.update(mass=out["target_static"]["checks"]["mass"], torque_budget=run["peak_requested_nm"]<=p["caps"]["requested_torque_nm"],
                  stress_budget=run["stress_pa"]<=p["caps"]["stress_pa"])
    if set(checks) != set(control["checks"]):
        raise ValueError("Changed motion gates")
    out.update(run=run, checks=checks, status="passed" if all(checks.values()) else "failed")
    return out


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
