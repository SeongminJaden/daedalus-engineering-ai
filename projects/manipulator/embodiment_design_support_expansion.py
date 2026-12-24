"""Training-only, per-design residual and displacement hull on authored point demonstrations."""
import hashlib
import itertools
import json

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_clone_gain_static_choice as static

panel = static.source.panel
gate = panel.gate
bc = gate.adapter.bc
digest = panel.prior._digest
# Fixed base-frame goals, shared by every arm. Each motion starts independently from SEED.
TRAIN_GOALS = tuple(itertools.product((.488,.512),(.138,.162),(-.012,.012)))
TEST_GOALS = ((.497,.147,.004),(.505,.154,-.006),(.540,.180,.040))
SEED = (0.,-.5,1.,0.,-.5,0.)
CAPS = dict(peak_abs_holding_nm=4.,peak_root_stress_pa=100000.,peak_tip_displacement_m=.5e-6)


def fit(training, checkpoint, extra, design_sha):
    bc.verify(training)
    bc.verify(checkpoint)
    if ("synthetic_training" not in training["permitted_use"] or checkpoint["train_sha256"] != training["content_sha256"]
        or any(e["task"]["split"] != "train" for e in training["episodes"])):
        raise ValueError("Training permission, split or checkpoint mismatch")
    if (len(extra) != len(TRAIN_GOALS) or any(r["design_sha256"] != design_sha or r["split"] != "train"
            or r["goal_xyz"] != list(goal) for r, goal in zip(extra,TRAIN_GOALS,strict=True))):
        raise ValueError("Invalid design or training roster")
    rows = [s for e in training["episodes"] for s in e["samples"]] + extra
    x = np.array([np.subtract(r["goal_xyz"],r["tool_xyz"]) for r in rows])
    y = np.array([r["action_m"] for r in rows])
    weights = np.array(checkpoint["weights"])
    residual = np.linalg.solve(x.T@x + bc.RIDGE*np.eye(3), x.T@(y-x@weights))
    return dict(schema="daedalus.design_support_residual.v1", design_sha256=design_sha,
                ridge_m2=bc.RIDGE, weights=np.round(weights+residual,12).tolist(),
                training_sha256=training["content_sha256"], checkpoint_sha256=checkpoint["content_sha256"],
                demonstrations_sha256=digest(extra), support=np.unique(x,axis=0).tolist())


def issue(model, request, design_sha):
    if model["design_sha256"] != design_sha or request != gate.adapter.make_request(request["tool_xyz"],request["goal_xyz"]):
        raise ValueError("Request or design mismatch")
    delta = np.subtract(request["goal_xyz"],request["tool_xyz"])
    planes = ConvexHull(model["support"]).equations
    distance = float(max(planes[:,:3]@delta+planes[:,3]))
    command = None
    if distance <= gate.EPS_M:
        command = (request["tool_xyz"] + delta@np.array(model["weights"])).tolist()
    return dict(distance_m=distance, command_m=command)


def score(arm, goal, command):
    if command is None:
        return None
    result = panel.prior.retarget(arm,SEED,command,goal)
    mechanics = None
    if result["status"] == "converged" and result["within_limits"]:
        mechanics = static.response(arm,static.beam.section(arm),result,goal)
    return dict(ik=result, mechanics=mechanics, scenario_pass=bool(mechanics and result["goal_pass"] and
                all(mechanics[k] <= cap for k,cap in CAPS.items())))


def study():
    contract = gate.adapter.contract()
    raw = (gate.data/bc.TRAIN).read_bytes()
    if hashlib.sha256(raw).hexdigest() != gate.prior.TRAIN_FILE_SHA:
        raise ValueError("Unexpected baseline training file")
    training = json.loads(raw)
    checkpoint = json.loads((gate.data/bc.CHECKPOINT).read_bytes())
    teacher = bc.teacher()
    old = [r for e in training["episodes"] for r in e["samples"]]
    if set(TEST_GOALS) & (set(TRAIN_GOALS) | {tuple(r["goal_xyz"]) for r in old}):
        raise ValueError("Test goal leakage")
    rows = []
    for name,change in static.source.stations.DESIGNS:
        arm = panel.prior._changed_forearm_length(panel.prior.build_arm(),change)
        design_sha = digest(arm.model_dump(mode="json"))
        tool = forward_kinematics(arm,SEED).tool_position().tolist()
        extra = [dict(split="train",design_sha256=design_sha,tool_xyz=tool,goal_xyz=list(g),
                      action_m=(teacher["gain"]*np.subtract(g,tool)).tolist()) for g in TRAIN_GOALS]
        model = fit(training,checkpoint,extra,design_sha)
        if any(np.array_equal(np.subtract(g,tool),x) for g in TEST_GOALS for x in model["support"]):
            raise ValueError("Exact test displacement in training")
        tests = []
        for g in TEST_GOALS:
            goal = list(g)
            request = gate.adapter.make_request(tool,goal)
            decision = gate.gated_infer(request)
            frozen = decision["clone_response"]
            adapted = issue(model,request,design_sha)
            tests.append(dict(goal_m=goal,request=request,baseline_gate=decision,
                              baseline=score(arm,goal,frozen["command_target_xyz_m"] if frozen else None),
                              adapted_gate=adapted, adapted=score(arm,goal,adapted["command_m"])))
        rows.append(dict(design=name,model=model,model_sha256=digest(model),training_records=extra,tests=tests))
    return dict(schema="daedalus.design_support_expansion.v1",seed_q_rad=SEED,baseline_contract=contract,
                teacher_sha256=teacher["content_sha256"],training_file_sha256=gate.prior.TRAIN_FILE_SHA,
                provenance="Project-authored synthetic one-step teacher labels; authorized for training and paired evaluation.",
                test_split="pilot-only held-out point goals",test_goals_sha256=digest(TEST_GOALS),
                goal_limit_m=panel.prior.TASK_TOL_M,static_limits=CAPS,rows=rows)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
