"""Conservative link-envelope separation along linear joint interpolation of tracked states."""
import json
import math
import numpy as np

from . import embodiment_riser_branch_clearance as sampled
from .stock_interference import _relative_radii, _tracking_chord, _tracking_lower

PARENT="embodiment-riser-branch-clearance-v1.json"
PARENT_SHA="86b778e80e2f89df8c7fe0b8e471beb4de6ec31724e98f89a92a53561cdbc288"


def bound(left,right,dq,radii):
    # Relative distal-box motion to the nearer endpoint, in the proximal link frame.
    loss=math.fsum(_tracking_chord(r,abs(dq[i])/2,1.) for i,_,r in radii)
    return _tracking_lower(min(left,right),loss),loss


def scan(arm,poses,source):
    sizes=source["link_size_local_xyz_m"]
    pairs=[tuple(r["pair"]) for r in source["pairs"]]
    bodies={n:(n,np.array([v[0]/2,0.,0.]),np.array(v)/2) for n,v in sizes.items()}
    radii=_relative_radii(arm,bodies,pairs)
    minima={}
    previous={}
    for tick,q in enumerate(poses):
        fk=sampled.forward_kinematics(arm,q)
        boxes={n:sampled.box(fk.link_transforms[n],v) for n,v in sizes.items()}
        margins={}
        for pair in pairs:
            gap=sampled.box_projection_margin(*boxes[pair[0]],*boxes[pair[1]])
            margins[pair]=math.nextafter(gap["projection_margin_m"]-gap["roundoff_guard_m"],-math.inf)
            if tick:
                lower,loss=bound(previous[pair],margins[pair],np.subtract(q,poses[tick-1]),radii[pair])
                if pair not in minima or lower<minima[pair]["signed_lower_m"]:
                    minima[pair]=dict(pair=list(pair),start_tick=tick-1,end_tick=tick,
                                      start_q_rad=poses[tick-1],end_q_rad=q,endpoint_lower_m=[previous[pair],margins[pair]],
                                      relative_motion_allowance_m=loss,signed_lower_m=lower)
        previous=margins
    return list(minima.values())


def study():
    fb=sampled.feedback
    source=fb.runner.fixture.load(PARENT,PARENT_SHA)
    parent=fb.runner.fixture.load(sampled.PARENT,source["parent_sha256"])
    poses=[]
    def capture(tick,q):
        if tick!=len(poses):
            raise ValueError("Noncontiguous pose ticks")
        poses.append(list(q))
    terminal=[]
    replay=fb.study(observe_pose=capture,observe_final_pose=lambda tick,q:terminal.append((tick,q)))
    final,=terminal
    capture(*final)
    digest=fb.runner.fixture.digest(poses[:-1])
    if (digest!=source["pose_history_sha256"] or len(poses)!=source["sample_count"]+1
        or json.loads(json.dumps(replay,allow_nan=False))!=parent):
        raise ValueError("Tracked pose history or feedback outcomes differ")
    _,_,base=next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    geom=fb.runner.fixture.load(fb.PARENT,parent["parent_sha256"])
    arm=fb.loads.prior.ep.peak.beam.section_arm(base,geom["section_mm"])
    rows=scan(arm,poses,source)
    return dict(schema="daedalus.riser_interpolated_clearance.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,
                original_pose_history_sha256=digest,extended_pose_history_sha256=fb.runner.fixture.digest(poses),
                final_q_rad=poses[-1],final_time_s=(len(poses)-1)/192,interval_count=len(poses)-1,interval_s=1/192,
                full_feedback_replay_equal=True,interval_pair_checks=(len(poses)-1)*len(rows),pair_minima=rows,
                all_interpolated_pairs_separated=all(r["signed_lower_m"]>0 for r in rows),
                attachment_clearance=source["attachment_clearance"],environment_clearance=source["environment_clearance"],
                scope="Direct linear interpolation of physical joint coordinates between consecutive 192 Hz rigid poses, "
                      "including final RK4 result. Guarded endpoint SAT projections minus a relative-motion chord bound "
                      "cover nonadjacent outer link boxes only. Actual intra-step dynamics, adjacency, solid attachments, "
                      "environment and hardware remain unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
