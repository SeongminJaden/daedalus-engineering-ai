"""One symmetry-defined synthetic training shell and one archived cap-plunger retest."""
import itertools
import math

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap

io, sim = cap.io, cap.sim
EVALUATION = ("embodiment-cap-plunger-transfer-v1.json",
              "1dba2158e5a36966aede5278e5667e1cb26343aef9cec1807bcc3b6f0d1bfdef")
PLAN = dict(origin_mm=[285,-185,145], directions="signed axis and face diagonals",
            radius="circumsphere of prior teaching cube", examples=18,
            labels="registered Cartesian teacher gain times displacement", split="synthetic_train")


def train():
    prior = io.pinned(cap.indicator.MODEL)["model"]
    if io.digest(prior["body"]) != prior["sha256"]:
        raise ValueError("Changed parent model")
    teacher = sim.source.radial.bc.teacher()
    origin = np.array(PLAN["origin_mm"]) / 1000
    radius = prior["body"]["radius_m"]
    rows = []
    for direction in itertools.product((-1, 0, 1), repeat=3):
        if sum(bool(x) for x in direction) in (1, 2):
            delta = radius * np.array(direction) / np.linalg.norm(direction)
            rows.append(dict(tool_m=origin.tolist(), goal_m=(origin+delta).tolist(),
                             delta_m=delta.tolist(), label_m=(teacher["gain"]*delta).tolist()))
    x = np.array([r["delta_m"] for r in rows])
    y = np.array([r["label_m"] for r in rows])
    matrix, _, rank, _ = np.linalg.lstsq(x, y, rcond=None)
    if rank != 3 or len(rows) != PLAN["examples"] or not np.allclose(x@matrix, y, atol=1e-12, rtol=0):
        raise ValueError("Invalid teaching data")
    body = dict(schema="daedalus.axis_face_shell.v1", plan=PLAN, parent_sha256=prior["sha256"],
                teacher_sha256=teacher["content_sha256"], training_sha256=io.digest(rows),
                radius_m=radius, matrix=matrix.tolist(), facets=ConvexHull(x).equations.tolist())
    return rows, dict(body=body, sha256=io.digest(body))


def decide(model, baseline, tool, goal):
    result = cap.indicator.previous.infer(model,baseline,tool,goal)
    if result is not baseline and result["command_m"] is not None:
        result = dict(result,branch="axis_face_shell_linear")
    return result


def audit():
    rows, model = train()
    old = io.pinned(EVALUATION)
    p = old["protocol"]
    nom = io.pinned(cap.NOMINAL)
    state = cap.verify_release(nom)
    bc = sim.source.radial.bc
    arm = sim.source.transfer.wall.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(nom["section_mm"]))
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal = p["goal_m"]
    if (old["protocol_sha256"] != io.digest(p) or old["status"] != "abstained" or
            tool != old["tool_m"] or p["release_sha256"] != io.digest(state) or
            p["model_sha256"] != model["body"]["parent_sha256"] or p["identity"] != nom["identity"] or
            not old["spacing"]["eligible"] or old["historical_overlap"] or old["training_delta_gap_m"] < .004):
        raise ValueError("Different evaluation task or handoff")
    delta = np.subtract(goal, tool)
    gaps = dict(goal_m=min(math.dist(goal,r["goal_m"]) for r in rows),
                delta_m=min(math.dist(delta,r["delta_m"]) for r in rows))
    action = ik = forecast = run = None
    status = "excluded_training"
    if min(gaps.values()) >= .004:
        action = decide(model,old["action"],tool,goal)
        status = action["status"]
        if action["command_m"] is not None:
            ik = bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
            status = "ik_failed"
            if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                end = ik["retarget_q_rad"]
                forecast = cap.timing.forecast(arm,state,end,p["identity"],p["caps"],p["limits"],p["payload_kg"],p["ticks"])
                status = "forecast_withheld"
                if forecast["allow"]:
                    stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                    run = cap.loaded.movement(arm,arm,stock,state,end,goal,p["ticks"],p["identity"]["inertia_kg_m2"],
                                              io.pinned(cap.source.parent.PREP),mass=p["payload_kg"])
                    status = action["status"]
    donor = dict(io.pinned(cap.source.NOMINAL),release=state,identity=p["identity"])
    assessment = cap.parent.replay.guide.mark(goal,status,forecast,run,donor)
    return dict(schema="daedalus.cap_plunger_curriculum.v1", training=rows, model=model, gaps=gaps,
                sources=dict((EVALUATION,cap.NOMINAL,cap.indicator.MODEL,cap.source.NOMINAL,cap.source.parent.PREP)),
                protocol_sha256=old["protocol_sha256"], release_sha256=p["release_sha256"], baseline=old["action"],
                goal_m=goal, tool_m=tool, status=status, action=action,ik=ik,forecast=forecast,run=run,assessment=assessment,
                scope="One reused synthetic target withheld from fitting. Teacher-generated training labels. No target reselection.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
