"""Independent synthetic cube lessons and a predeclared label-roll arbor standoff point."""
import itertools
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_frame_pan_midpoint as prior

d=prior.prior
pan=prior.pan
io=prior.io
adapter=pan.prior.curriculum.adapter
MID=("embodiment-frame-pan-midpoint-v1.json","43cd176ffb1dbe89bd1229de89212e0048b7269bdce1ce3b0b50efbbbe66be73")
TRAIN=dict(family="synthetic 200 mm XYZ calibration cube",center_mm=[250,-190,200],half_side_mm=100,
           observations="center to each of eight signed corners",split="synthetic_training")
FIXTURE=dict(family="synthetic label-roll arbor standoff",foot_mm=[350,275,55],axle_height_mm=40,clearance_mm=15)
GOAL=[FIXTURE["foot_mm"][0]/1000,FIXTURE["foot_mm"][1]/1000,
      (FIXTURE["foot_mm"][2]+FIXTURE["axle_height_mm"]+FIXTURE["clearance_mm"])/1000]


def train(slides):
    original,teacher_id=adapter.load(adapter.fmt.ROOT,adapter.TRAIN,"source_teacher_sha256")
    teacher=pan.prior.curriculum.bc_teacher.teacher()
    parent=slides["model"]
    if (teacher["content_sha256"]!=teacher_id or io.digest(parent["body"])!=parent["sha256"] or
            io.digest(slides["training_rows"])!=parent["body"]["extra_training_sha256"]):
        raise ValueError("Different training provenance")
    center=np.array(TRAIN["center_mm"])/1000
    additions=[]
    for sign in itertools.product((-1,1),repeat=3):
        delta=np.array(sign)*TRAIN["half_side_mm"]/1000
        additions.append(dict(tool_m=center.tolist(),goal_m=(center+delta).tolist(),delta_m=delta.tolist(),
                              label_m=(teacher["gain"]*delta).tolist()))
    all_rows=original+slides["training_rows"]+additions
    fit=adapter.fit([adapter.encode_record(r,adapter.TRAIN_FRAME) for r in all_rows],teacher_id)
    body=dict(fit["body"],schema="daedalus.frame_diagonal_cube.v1",parent=parent["sha256"],
              cube_plan_sha256=io.digest(TRAIN),cube_lessons_sha256=io.digest(additions))
    return additions,dict(body=body,sha256=io.digest(body))


def midpoint(root):
    return adapter.fmt.read(root,*MID)


def report():
    slides=io.pinned(pan.prior.ADAPTED)
    additions,model=train(slides)
    mid=midpoint(adapter.fmt.ROOT)
    if [r["status"] for r in mid["legs"]]!=["excluded","blocked_predecessor"] or mid["completed"]:
        raise ValueError("Changed midpoint control")
    refs=(prior.DIRECT,d.selector.PAN,pan.prior.curriculum.audit.CARTON,pan.prior.curriculum.audit.MODEL,
          prior.seq.prior.static.FIXTURE,prior.seq.prior.replay.source.NOMINAL)
    direct,old,carton,frozen,record,donor=map(io.pinned,refs)
    state=prior.seq.prior.replay.check_release(record,donor)
    src=prior.seq.prior.static.dowel
    geo,bc=src.sim.source.transfer.wall,src.sim.source.radial.bc
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    props=geo.properties(arm)
    tool=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    if (tool!=direct["tool_m"] or props!=donor["properties"] or io.digest(state)!=direct["registration"]["start_sha256"]):
        raise ValueError("Different achieved release")
    hist,lessons=pan.banks(arm,carton,slides["training_rows"])
    if io.digest(hist)!=old["registration"]["history_sha256"] or io.digest(lessons)!=old["registration"]["training_sha256"]:
        raise ValueError("Unmatched exclusion bank")
    add=pan.fixture.prior.s.history.strip.relay.cap.parent.gate.prior.rack.ferrule.append_history
    pan_goal=direct["registration"]["goal_m"]
    hist=add(hist,[dict(goal_m=pan_goal,tool_m=t) for t in (tool,old["tool_m"])]+
                  [dict(goal_m=mid["registration"]["goals_m"][0],tool_m=tool)])
    lessons=lessons+additions
    reg=dict(fixture=FIXTURE,goal_m=GOAL,training=TRAIN,model_sha256=model["sha256"],baseline=slides["model"]["sha256"],
             sources=dict((*refs,MID,pan.prior.ADAPTED)),start_sha256=io.digest(state),design=donor["identity"],
             caps=donor["caps"],payload_kg=donor["payload_kg"],history_sha256=io.digest(hist),
             training_sha256=io.digest(lessons),historical_min_m=.020,training_min_m=.004,
             static_only=True,coordinate_frame="robot base")
    seal=io.digest(reg)
    gate=pan.fixture.prior.s.admission(GOAL,tool,hist,lessons)
    gate["admitted"]=gate["admitted"] and gate["historical_goal_gap_m"]>=reg["historical_min_m"]
    rows={}
    endpoints={}
    for name,policy in (("signed_axis",slides["model"]),("cube",model)):
        actions={"hull":None,"radial":None}
        if gate["admitted"]:
            frame=frozen["evaluation_frame"]
            rot,off=adapter.frame(frame)
            actions=adapter.predict(policy,1000*(rot.T@(np.array(tool)-off)),1000*(rot.T@(np.array(GOAL)-off)),frame)
        rows[name]={}
        for method,cmd in actions.items():
            key=None
            status="excluded" if not gate["admitted"] else "abstained"
            if cmd is not None:
                key=io.digest(cmd)
                if key not in endpoints:
                    ik=bc.solve_position(arm,cmd,state["q_rad"],.0001,[4.]*6,70,2700.)
                    ep=None
                    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
                        stock=src.sim.rail.edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
                        ep=src.endpoint(arm,props,stock,ik["retarget_q_rad"],GOAL,donor["identity"]["mass_kg"],donor)
                    endpoints[key]=dict(ik=ik,static=ep)
                ep=endpoints[key]["static"]
                status="ik_failed" if ep is None else "static_pass" if ep["eligible"] else "static_fail"
            rows[name][method]=dict(status=status,command_m=cmd,endpoint_id=key,dynamics=None)
    return dict(schema="daedalus.frame_diagonal_cube_transfer.v1",registration=reg,registration_sha256=seal,
                additions=additions,model=model,admission=gate,request_length_m=math.dist(tool,GOAL),rows=rows,
                endpoints=endpoints,midpoint_control=["excluded","blocked_predecessor"],
                scope="One newly authored fixture registered before scoring, archived commissioning, synthetic shared teacher. "
                      "No midpoint replacement, trajectory, physical calibration, contact or hardware evaluation.")


if __name__=="__main__":
    import json
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
