"""Train on three rotated calibration cubes and test the sealed, previously abstained bore requests."""
import itertools
import math

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics

from . import embodiment_offset_bore_gate as prior

io, sim, gate, source = prior.io, prior.sim, prior.gate, prior.source
EVALUATION = ("embodiment-offset-bore-gate-v1.json", "2ed9cdbc28d7c8cefb05d335c213a0bd789c21ac2002ea570da7b3ffeca5d09f")
LESSONS = dict(family="rotated_cube_teaching_jig", split="synthetic_train", origin_mm=[260,-120,180],
               axes=[0,1,2], rotation_degrees=45, half_width_mm=50, support="union of three individual taught hulls")


def train(parent_sha):
    teacher = sim.source.radial.bc.teacher()
    rows, hulls = [], []
    angle = math.radians(LESSONS["rotation_degrees"])
    for axis in LESSONS["axes"]:
        i,j = (axis+1)%3, (axis+2)%3
        rotation = np.eye(3)
        rotation[np.ix_([i,j],[i,j])] = [[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]]
        points = []
        for corner in itertools.product((-1,1),repeat=3):
            delta = rotation @ (np.asarray(corner)*LESSONS["half_width_mm"]/1000)
            origin = np.asarray(LESSONS["origin_mm"])/1000
            rows.append(dict(axis=axis, tool_m=origin.tolist(), delta_m=delta.tolist(), goal_m=(origin+delta).tolist(),
                             label_m=(teacher["gain"]*delta).tolist()))
            points.append(delta)
        hulls.append(ConvexHull(points).equations.tolist())
    x,y = (np.array([r[k] for r in rows]) for k in ("delta_m","label_m"))
    coeff, _, rank, _ = np.linalg.lstsq(x,y,rcond=None)
    if rank != 3 or not np.allclose(x@coeff,y,rtol=0,atol=1e-12):
        raise ValueError("Inconsistent teaching law")
    body = dict(schema="daedalus.three_rotated_teaching_cubes.v1",training=LESSONS,rows_sha256=io.digest(rows),
                teacher_sha256=teacher["content_sha256"],parent_sha256=parent_sha,hulls=hulls,coefficients=coeff.tolist())
    return rows,dict(body=body,sha256=io.digest(body))


def query(model, baseline, tool, goal):
    body = model["body"]
    if io.digest(body) != model["sha256"]:
        raise ValueError("Changed model")
    if baseline["command_m"] is not None or baseline["status"] != "abstained":
        return baseline
    delta = np.subtract(goal,tool)
    margins = [float(max(h[:,:3]@delta+h[:,3])) for h in map(np.asarray,body["hulls"])]
    allow = min(margins) <= 1e-12
    return dict(status="issued" if allow else "abstained", branch="three_rotated_teaching_cubes" if allow else None,
                hull_margins_m=margins, command_m=(tool+delta@body["coefficients"]).tolist() if allow else None)


def audit():
    cable = io.pinned(gate.prior.CABLE)
    lessons, model = train(cable["model"]["sha256"])
    evaluation = io.pinned(EVALUATION)
    p = evaluation["protocol"]
    seal = io.digest([EVALUATION, p, model["sha256"]])
    calibrated = io.pinned(prior.parent.CALIBRATION)
    prep = io.pinned(source.parent.PREP)
    if (io.digest(p) != evaluation["protocol_sha256"] or p["policy_sha256"] != model["body"]["parent_sha256"]
            or p["task"]["ticks"] != 32 or p["limits"] != prep["limits"] or
            p["models"] != {s:m["sha256"] for s,m in calibrated["models"].items()}):
        raise ValueError("Changed policy, deadline or evaluation gates")
    trials = []
    for section, ref in zip(prior.parent.aspect.SECTIONS,(source.NOMINAL,prior.dev.ASPECT),strict=True):
        donor = io.pinned(ref)
        state = donor["release"]
        bc,geo = sim.source.radial.bc,sim.source.transfer.wall
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
        tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
        if (dict(identity=donor["identity"],release_sha256=io.digest(state)) != p["designs"][section]
                or geo.properties(arm) != donor["properties"] or donor["caps"] != p["caps"]
                or donor["rates_hz"] != p["rates_hz"] or donor["payload_kg"] != p["payload_kg"]
                or donor["limits"] != p["limits"]):
            raise ValueError("Unmatched plant")
        stock = sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        old = [r for r in evaluation["trials"] if r["section"] == section]
        if [r["assessment"]["goal_m"] for r in old] != p["goals_m"]:
            raise ValueError("Unmatched task roster")
        for row in old:
            goal = row["assessment"]["goal_m"]
            baseline = row["decision"]
            if baseline["status"] != "abstained" or baseline["command_m"] is not None:
                raise ValueError("Unexpected baseline decision")
            gaps = [min(math.dist(value,r[key]) for r in lessons) for value,key in
                    ((goal,"goal_m"),(np.subtract(goal,tool),"delta_m"))]
            action = ik = forecast = run = None
            status = "excluded_training"
            gate_predictions = None
            if min(gaps) >= prior.dev.replay.policy.SPACING:
                action = query(model,baseline,tool,goal)
                status = action["status"]
                if action["command_m"] is not None:
                    ik = bc.solve_position(arm,action["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
                    if ik["position_status"] == "reached" and ik["within_joint_limits"]:
                        end = ik["retarget_q_rad"]
                        forecast = gate.predict(arm,state,end,donor,32)
                        gate_predictions = {s:prior.parent.cal.adjusted(forecast,m) for s,m in calibrated["models"].items()}
                        run = gate.dynamics.movement(arm,stock,state,end,goal,32,donor["identity"]["inertia_kg_m2"],prep)
                    else:
                        status = "ik_failed"
            mark = prior.parent.cal.study.mark(goal,status,forecast,run,donor)
            trials.append(dict(section=section,goal_m=goal,tool_m=tool,training_gaps_m=dict(goal=gaps[0],delta=gaps[1]),
                               baseline=baseline,adapted=action,ik=ik,forecast=forecast,corrected=gate_predictions,
                               ungated_run=run,assessment=prior.parent.aspect.assess(mark,calibrated["models"])))
    return dict(schema="daedalus.offset_bore_lessons.v1",sources=dict([EVALUATION,gate.prior.CABLE,prior.parent.CALIBRATION,
                source.NOMINAL,prior.dev.ASPECT,source.parent.PREP]),training=lessons,model=model,protocol=p,
                evaluation_sha256=seal,trials=trials,scope="Evaluation targets excluded from training; reused fixture following baseline abstentions. Counterfactual runs for all issued reachable commands.")


if __name__ == "__main__":
    print(io.io.prior.encoded(audit()),end="")
