"""Synthetic rectangular bracket contacting the hollow flange rim and 90-degree tool box."""
import json
import math
import numpy as np

from . import embodiment_riser_tool_box as tool

sphere=tool.sphere
PARENT="embodiment-riser-tool-box-v1.json"
PARENT_SHA="5b71e54407577b8158e699da6b99d29ee489e5710bf1b5a129efecd9116ab8b3"
# Width along tool Y, height along tool Z. Narrow footprint is centered on +Y flange wall.
YZ_SIZE=np.array([.002,.014])


def area(a,b):
    return float(np.prod(np.maximum(0.,np.minimum(a[1],b[1])-np.maximum(a[0],b[0]))))


def contact(length,y,geom):
    center=np.array([y,0.])
    foot=(center-YZ_SIZE/2,center+YZ_SIZE/2)
    size=geom["flange_half_yz"]
    inner=size-geom["flange_wall"]
    rim=area(foot,(-size,size))-area(foot,(-inner,inner))
    toolarea=area(foot,(geom["tool_center_yz"]-geom["tool_half_yz"],geom["tool_center_yz"]+geom["tool_half_yz"]))
    face=float(np.prod(YZ_SIZE))
    gap=geom["gap"]-length
    reach="gap" if gap>1e-12 else "interference" if gap< -1e-12 else "contact"
    solid_faces=abs(rim-face)<1e-15 and abs(toolarea-face)<1e-15
    return dict(length_m=length,center_y_m=y,flange_rim_overlap_area_m2=rim,tool_projected_overlap_area_m2=toolarea,
                footprint_area_m2=face,flange_status="full_rim_contact" if abs(rim-face)<1e-15 else "incomplete_rim_contact",
                tool_status=reach,tool_signed_axial_gap_m=gap,both_full_faces_contact=bool(solid_faces and reach=="contact"))


def scan(arm,poses,sizes,length,y):
    names=[n for n in sizes if n!=sphere.MOUNT]
    half=np.r_[length,YZ_SIZE]/2
    center=np.array([half[0],y,0.])
    bodies={n:(n,np.array([sizes[n][0]/2,0.,0.]),np.array(sizes[n])/2) for n in names}
    bodies["bracket"]=(None,center,half)
    radii=sphere._relative_radii(arm,bodies,[(n,"bracket") for n in names])
    minima={}
    prev={}
    for tick,q in enumerate(poses):
        fk=sphere.sampled.forward_kinematics(arm,q)
        bracket=(fk.tool[:3,3]+fk.tool[:3,:3]@center,fk.tool[:3,:3],half)
        current={}
        for n in names:
            link=sphere.sampled.box(fk.link_transforms[n],sizes[n])
            sat=sphere.sampled.box_projection_margin(*link,*bracket)
            current[n]=math.nextafter(sat["projection_margin_m"]-sat["roundoff_guard_m"],-math.inf)
            if tick:
                lower,loss=sphere.interpolation.bound(prev[n],current[n],np.subtract(q,poses[tick-1]),radii[n,"bracket"])
                if n not in minima or lower<minima[n]["lower_m"]:
                    minima[n]=dict(lower_m=lower,interval_start_tick=tick-1,motion_allowance_m=loss,
                                   endpoint_lower_m=[prev[n],current[n]])
        prev=current
    return minima


def study():
    fb=sphere.sampled.feedback
    parent=fb.runner.fixture.load(PARENT,PARENT_SHA)
    sphere_parent=fb.runner.fixture.load(tool.PARENT,parent["parent_sha256"])
    interp=fb.runner.fixture.load(sphere.PARENT,sphere_parent["parent_sha256"])
    links=fb.runner.fixture.load(sphere.interpolation.PARENT,interp["parent_sha256"])
    original=fb.runner.fixture.load(sphere.sampled.PARENT,links["parent_sha256"])
    poses=[]
    def capture(tick,q):
        if tick!=len(poses):
            raise ValueError("Unexpected tracked pose tick")
        poses.append(list(q))
    terminal=[]
    live=fb.study(observe_pose=capture,observe_final_pose=lambda tick,q:terminal.append((tick,q)))
    final,=terminal
    capture(*final)
    if fb.runner.fixture.digest(poses)!=parent["pose_sha256"] or json.loads(json.dumps(live))!=original:
        raise ValueError("Complete feedback replay or pose history mismatch")
    src=fb.runner.fixture.load(fb.PARENT,live["parent_sha256"])
    _,_,base=next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    arm=fb.loads.prior.ep.peak.beam.section_arm(base,src["section_mm"])
    sizes=links["link_size_local_xyz_m"]
    if arm.tool_offset_m!=0 or arm.tip_link().name!=sphere.MOUNT:
        raise ValueError("Tool x=0 must coincide with flange end plane")
    half=np.array(parent["unrotated_size_xyz_mm"])/2000
    center=np.array(parent["center_tool_m"])
    tool90,=(c for c in parent["cases"] if c["rotation_tool_z_deg"]==90.)
    geom=dict(flange_half_yz=np.array(sizes[sphere.MOUNT][1:])/2,flange_wall=arm.tip_link().genome.section.wall_thickness_m,
              tool_center_yz=center[1:],tool_half_yz=half[[0,2]],gap=center[0]-half[1])
    cases=[]
    for name,length,y in (("nominal",.022,.018),("short",.020,.018),("long",.024,.018),("over_void",.022,0.)):
        row=contact(length,y,geom)
        by_link=scan(arm,poses,sizes,length,y)
        governing=min(by_link,key=lambda n:by_link[n]["lower_m"])
        compound=min(by_link[governing]["lower_m"],tool90["non_mounting"][tool90["limiting_link"]]["minimum_interval_bound_m"])
        cases.append(dict(name=name,**row,bracket_non_mounting=by_link,bracket_limiting_link=governing,
                          compound_non_mounting_lower_m=compound,passes_geometry=bool(compound>0 and row["both_full_faces_contact"])))
    return dict(schema="daedalus.riser_bracket.v1",parent_sha256=PARENT_SHA,pose_sha256=parent["pose_sha256"],
                shape="rectangular solid strut fixed to tool frame, spanning x=0 to x=length",size_yz_m=YZ_SIZE.tolist(),
                assumed_open_flange_wall_m=geom["flange_wall"],tool_box_yaw_deg=90,interval_count=len(poses)-1,cases=cases,
                scope="Face overlap uses the modeled sharp rectangular hollow flange rim and the synthetic solid tool face. "
                      "The five non-mounting links are screened for joint-linear interpolation. No cap plate, fastener, "
                      "joint strength, tolerances, added inertia, environment geometry or actual intra-step motion is modeled.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
