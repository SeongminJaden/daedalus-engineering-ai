"""One sealed signed-axis slide curriculum and retrospective carton endpoint evaluation."""
import json
import math
import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_frame_carton_rim as fixture
from . import embodiment_frame_demo_adapter as adapter
from . import embodiment_frame_support_diagnosis as audit
from . import embodiment_behavior_clone as bc_teacher

# Three separate synthetic slides; a center mark with 50 and 125 mm graduations on each side.
PLAN = dict(family="synthetic signed axis calibration slides", split="synthetic_train",
            centers_mm=[[280,-175,160],[290,-160,170],[300,-145,180]],
            axes=["x","y","z"], graduations_mm=[-125,-50,50,125])
fmt = adapter.fmt


def fit():
    base = fmt.read(fmt.ROOT,*audit.MODEL)["model"]
    teacher = bc_teacher.teacher()
    original, teacher_id = adapter.load(fmt.ROOT,adapter.TRAIN,"source_teacher_sha256")
    if (teacher["content_sha256"] != teacher_id or base["body"]["teacher"] != teacher_id
            or fmt.digest(base["body"]) != base["sha256"]):
        raise ValueError("Model and teacher differ")
    additions = []
    for axis,center in enumerate(PLAN["centers_mm"]):
        tool = np.asarray(center,dtype=float)/1000
        for length in PLAN["graduations_mm"]:
            delta = np.eye(3)[axis]*length/1000
            additions.append(dict(tool_m=tool.tolist(), goal_m=(tool+delta).tolist(),
                                  delta_m=delta.tolist(),label_m=(teacher["gain"]*delta).tolist()))
    encoded = [adapter.encode_record(r,adapter.TRAIN_FRAME) for r in original+additions]
    body = dict(adapter.fit(encoded,teacher_id)["body"], schema="daedalus.frame_axis_slide_adapter.v1",
                parent_sha256=base["sha256"], extra_plan_sha256=fmt.digest(PLAN),
                extra_training_sha256=fmt.digest(additions))
    return base,dict(body=body,sha256=fmt.digest(body)),additions


def separation(goal,tool,training):
    delta = np.subtract(goal,tool)
    return dict(goal_m=min(math.dist(goal,r["goal_m"]) for r in training),
                delta_m=min(math.dist(delta,r["delta_m"]) for r in training))


def report():
    frozen,adapted,training = fit()
    data = fmt.read(fmt.ROOT,*audit.CARTON)
    reg = data["registration"]
    if fmt.digest(reg)!=data["registration_sha256"] or reg["model"]!=frozen["sha256"]:
        raise ValueError("Unmatched evaluation protocol")
    src = fixture.prior.seq.prior.static.dowel
    donor = fixture.prior.io.pinned(src.source.NOMINAL)
    bc,geo = src.sim.source.radial.bc,src.sim.source.transfer.wall
    goal = reg["geometry"]["goal_m"]
    seed = reg["seed_q_rad"]
    frame = adapter.TEST_FRAME
    rot, off = adapter.frame(frame)
    local_goal = 1000*(rot.T@(np.asarray(goal)-off))
    rows = {}
    for name,change in src.LENGTHS:
        arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),change),tuple(donor["section_mm"]))
        props = geo.properties(arm)
        tool = forward_kinematics(arm,seed).tool_position().tolist()
        case = data["rows"][name]
        if (props["design_sha256"] != reg["designs"][name] or case["tool_m"] != tool
                or not case["admission"]["admitted"] or reg["caps"] != donor["caps"]
                or reg["payload_kg"] != donor["payload_kg"]):
            raise ValueError("Different evaluation inputs")
        gaps = separation(goal,tool,training)
        eligible = min(gaps.values()) >= reg["training_distance_m"]
        local_tool = 1000*(rot.T@(np.asarray(tool)-off))
        def assess(command):
            ik = bc.solve_position(arm,command,seed,reg["position_tolerance_m"],[4.]*6,reg["ik_iterations_per_seed"],2700.)
            ep = None
            if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                stock = src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                ep = src.endpoint(arm,props,stock,ik["retarget_q_rad"],goal,case["modeled_mass_kg"],donor)
            return dict(status="ik_failed" if ep is None else ("static_pass" if ep["eligible"] else "static_fail"),
                        ik=ik,stationary=ep)
        old = adapter.predict(frozen,local_tool,local_goal,frame)
        if any(v is not None or case["decisions"][k]["status"]!="abstained" for k,v in old.items()):
            raise ValueError("Frozen control mismatch")
        decisions = fixture.evaluate(dict(admitted=eligible),
                                     lambda:adapter.predict(adapted,local_tool,local_goal,frame),assess)
        rows[name] = dict(new_training_gaps=gaps, eligible=eligible,frozen=case["decisions"],adapted=decisions)
    return dict(schema="daedalus.frame_axis_curriculum.v1",plan=PLAN,training_rows=training,model=adapted,
                evaluation_source=audit.CARTON,baseline_source=audit.MODEL,evaluation_registration_sha256=data["registration_sha256"],
                rows=rows,scope="Known carton abstention motivated a longer synthetic training range. "
                "No carton coordinates or labels used to fit. Same two archived queries, same gates. "
                "Radial support away from slide directions assumes isotropy. Static endpoint calculation only.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
