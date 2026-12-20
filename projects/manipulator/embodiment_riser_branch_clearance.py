"""Sample tracked rigid link envelopes on the exploratory branch 1→4 feedback replay."""
from collections import Counter
import json
import math
import numpy as np

from . import embodiment_riser_branch_feedback as feedback
from .stock_interference import box_projection_margin, forward_kinematics

PARENT="embodiment-riser-branch-feedback-v1.json"
PARENT_SHA="3c86937e42d3125cfe3d9babc424f18be06d7271bc6b8befccf5dd9280a8aa77"


def box(frame,size):
    half=np.asarray(size)/2
    return frame[:3,3]+frame[:3,0]*half[0],frame[:3,:3],half


def point_distance(point,c,r,h):
    return float(np.linalg.norm(np.maximum(abs(r.T@(point-c))-h,0.)))


def scan(arm,positions,com):
    names=[j.child for j in arm.ordered_joints()]
    sizes={n:[arm.link(n).length_m,arm.link(n).genome.section.outer_height_m,arm.link(n).genome.section.outer_width_m] for n in names}
    pairs=[(l,r) for i,l in enumerate(names) for r in names[i+2:]]
    rows={p:dict(pair=list(p),status_counts=Counter()) for p in pairs}
    minimum_point={}
    for tick,q in enumerate(positions):
        fk=forward_kinematics(arm,q)
        boxes={n:box(fk.link_transforms[n],sizes[n]) for n in names}
        point=fk.tool[:3,3]+fk.tool[:3,:3]@com
        for n,shape in boxes.items():
            dist=point_distance(point,*shape)
            if n not in minimum_point or dist<minimum_point[n]["distance_m"]:
                minimum_point[n]=dict(distance_m=dist,tick=tick,time_s=tick/192)
        for pair in pairs:
            gap=box_projection_margin(*boxes[pair[0]],*boxes[pair[1]])
            row=rows[pair]
            row["status_counts"][gap["status"]]+=1
            lower=math.nextafter(gap["projection_margin_m"]-gap["roundoff_guard_m"],-math.inf)
            if "worst" not in row or lower<row["worst"]["guarded_projection_m"]:
                row["worst"]=dict(**gap,guarded_projection_m=lower,tick=tick,time_s=tick/192,q_rad=q)
    return dict(link_size_local_xyz_m=sizes,pairs=list(rows.values()),excluded_adjacent_pairs=list(zip(names,names[1:])),
                all_nonadjacent_sampled_separated=all(r["status_counts"]=={"separated":len(positions)} for r in rows.values()),
                point_payload_center_to_link_boxes=minimum_point)


def study():
    runner=feedback.runner
    parent=runner.fixture.load(PARENT,PARENT_SHA)
    poses=[]
    def capture(tick,q):
        if tick!=len(poses):
            raise ValueError("Discontinuous observer samples")
        poses.append(list(q))
    replay=feedback.study(observe_pose=capture)
    if json.loads(json.dumps(replay,allow_nan=False))!=parent or len(poses)!=768:
        raise ValueError("Replay differs from frozen 1→4 feedback outcomes")
    geom=runner.fixture.load(feedback.PARENT,parent["parent_sha256"])
    _,_,base=next(t for t in runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    arm=feedback.loads.prior.ep.peak.beam.section_arm(base,geom["section_mm"])
    return dict(schema="daedalus.riser_branch_clearance.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,
                task_sha256=parent["task_sha256"],branch=parent["branch"],sample_count=len(poses),
                sample_rate_hz=192,last_sample_s=(len(poses)-1)/192,pose_history_sha256=runner.fixture.digest(poses),
                full_feedback_replay_equal=True,payload_center_tool_m=geom["payload_com_tool_m"],
                **scan(arm,poses,np.array(geom["payload_com_tool_m"])),
                attachment_clearance="unassessed: only a point payload center is supplied; no solid attachment geometry",
                environment_clearance="unassessed: no registered obstacle solids",
                scope="Ten nonadjacent pairs of six rigid rectangular section envelopes at RK4 substep starts. "
                      "A positive guarded projection is a lower bound on box distance. Adjacent articulation, detailed joints, "
                      "cables, finite payload, swept intervals and the final post-step pose are outside this check.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
