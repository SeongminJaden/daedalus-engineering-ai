"""Directional tool-box envelope and matched circumsphere on tracked branch 1→4."""
import json
import math
from collections import Counter
import numpy as np
from scipy.spatial.transform import Rotation

from . import embodiment_riser_attachment as sphere

PARENT="embodiment-riser-attachment-v1.json"
PARENT_SHA="68df7b0d8ae4d0406c01a3c76c6014026511a9ae42cbe27470132b57da8dc121"
RADIUS=.125
HALF=np.array([.123,.018,math.sqrt(RADIUS**2-.123**2-.018**2)])
ANGLES=(0.,45.,90.)


def overlap_witness(a,b):
    ca,ra,ha=a
    cb,rb,hb=b
    g=sphere.GUARD
    p=ca+ra@np.clip(ra.T@(cb-ca),-ha+4*g,ha-4*g)
    return p.tolist() if (np.all(np.abs(ra.T@(p-ca))<ha-g) and np.all(np.abs(rb.T@(p-cb))<hb-g)) else None


def scan(arm,poses,sizes,center,angle):
    rotation=Rotation.from_euler("z",angle,degrees=True).as_matrix()
    # Enclose rotated corners for configuration-independent joint radii only.
    bodies={n:(n,np.array([v[0]/2,0.,0.]),np.array(v)/2) for n,v in sizes.items()}
    bodies["tool_box"]=(None,center,np.abs(rotation)@HALF)
    rel=sphere._relative_radii(arm,bodies,[(n,"tool_box") for n in sizes])
    results={n:dict(status_counts=Counter()) for n in sizes}
    previous={}
    for tick,q in enumerate(poses):
        fk=sphere.sampled.forward_kinematics(arm,q)
        tool=(fk.tool[:3,3]+fk.tool[:3,:3]@center,fk.tool[:3,:3]@rotation,HALF)
        gaps={}
        for n,size in sizes.items():
            link=sphere.sampled.box(fk.link_transforms[n],size)
            sat=sphere.sampled.box_projection_margin(*link,*tool)
            status=sat["status"]
            row=results[n]
            if status!="separated":
                witness=overlap_witness(link,tool)
                if witness is not None:
                    status="envelope_overlap"
                    if "interior_witness" not in row:
                        row["interior_witness"]=dict(tick=tick,point_base_m=witness)
            row["status_counts"][status]+=1
            gaps[n]=math.nextafter(sat["projection_margin_m"]-sat["roundoff_guard_m"],-math.inf)
            if tick:
                bound,loss=sphere.interpolation.bound(previous[n],gaps[n],np.subtract(q,poses[tick-1]),rel[n,"tool_box"])
                if "minimum_interval_bound_m" not in row or bound<row["minimum_interval_bound_m"]:
                    row.update(minimum_interval_bound_m=bound,interval_start_tick=tick-1,relative_motion_allowance_m=loss,
                               endpoint_guarded_projection_m=[previous[n],gaps[n]])
        previous=gaps
    for row in results.values():
        row["status"]=("sampled_overlap" if row["status_counts"]["envelope_overlap"] else
                       "separated_interpolation" if row["minimum_interval_bound_m"]>0 else "contact_or_unresolved")
    mount=results.pop(sphere.MOUNT)
    return dict(rotation_tool_z_deg=angle,non_mounting=results,excluded_mount=mount,
                limiting_link=min(results,key=lambda n:results[n]["minimum_interval_bound_m"]),
                all_non_mounting_separated=all(r["status"]=="separated_interpolation" for r in results.values()))


def study():
    fb=sphere.sampled.feedback
    parent=fb.runner.fixture.load(PARENT,PARENT_SHA)
    interp=fb.runner.fixture.load(sphere.PARENT,parent["parent_sha256"])
    src=fb.runner.fixture.load(sphere.interpolation.PARENT,interp["parent_sha256"])
    original=fb.runner.fixture.load(sphere.sampled.PARENT,src["parent_sha256"])
    positions=[]
    def capture(tick,q):
        if tick!=len(positions):
            raise ValueError("Unexpected tracked tick")
        positions.append(list(q))
    final=[]
    live=fb.study(observe_pose=capture,observe_final_pose=lambda tick,q:final.append((tick,q)))
    endpoint,=final
    capture(*endpoint)
    if fb.runner.fixture.digest(positions)!=parent["pose_sha256"] or json.loads(json.dumps(live))!=original:
        raise ValueError("Tracked replay differs from frozen record")
    _,_,base=next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    geom=fb.runner.fixture.load(fb.PARENT,live["parent_sha256"])
    arm=fb.loads.prior.ep.peak.beam.section_arm(base,geom["section_mm"])
    control,=(r for r in parent["cases"] if r["radius_mm"]==1000*RADIUS)
    center=np.array(parent["center_tool_m"])
    rows=[scan(arm,positions,src["link_size_local_xyz_m"],center,angle) for angle in ANGLES]
    return dict(schema="daedalus.riser_tool_box.v1",parent_sha256=PARENT_SHA,pose_sha256=parent["pose_sha256"],
                sample_count=len(positions),interval_count=len(positions)-1,interval_s=1/192,center_tool_m=center.tolist(),
                unrotated_size_xyz_mm=(2000*HALF).tolist(),circumsphere_radius_mm=1000*RADIUS,sphere_comparison=control,
                assumed_mount=sphere.MOUNT,cases=rows,
                scope="Three fixed orientations of one synthetic rigid box, rotated about tool Z through its center. "
                      "SAT separation bounds on joint-linear intervals; negative projection is not a penetration depth. "
                      "Mount overlap is recorded separately. No mounting hardware, obstacles, measured payload solid, "
                      "inertial redesign or actual within-step dynamics qualification.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
