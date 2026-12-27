"""A single positive-axis shoulder stand-off sized from the outer stock projection."""
import itertools
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_grating_spring_mount as mount

io = mount.io
CONTROL = ("embodiment-grating-spring-mount-v1.json","598dea2dc7b7d0b184bccd5cef706f35e1a092da54f1fcd24ece0db032887f3f")
ALLOWANCE_M = .001


def standoff(link,axis,radius):
    section = link.genome.section
    corners = itertools.product((0,link.length_m),(-section.outer_height_m/2,section.outer_height_m/2),
                                 (-section.outer_width_m/2,section.outer_width_m/2))
    return max(np.dot(axis,corner) for corner in corners)+radius+ALLOWANCE_M


def shifted(arm,joint,q,control,spec,offset):
    pose = forward_kinematics(arm,q)
    axis = pose.joint_axes[joint.name]
    orig = pose.joint_origins[joint.name]
    a,b = [np.asarray(control[k])+axis*offset for k in ("anchor_world_m","lug_world_m")]
    geom = mount.choice.spring.at_angle(q[1],spec)
    force = geom["tension_n"]*(a-b)/np.linalg.norm(a-b)
    torque = np.cross(b-orig,force)
    baseline = np.cross(np.asarray(control["lug_world_m"])-orig,force)
    if not (math.isclose(math.dist(a,b),geom["pin_distance_m"],abs_tol=1e-12,rel_tol=0) and
            math.isclose(torque@axis,geom["assist_nm"],abs_tol=1e-12,rel_tol=0)):
        raise ValueError("Translation changed length or shoulder torque")
    radius = mount.choice.spring.properties(spec)["outer_diameter_m"]/2
    gaps,hosts = {},{}
    for link in arm.links:
        tr = pose.link_transforms[link.name]
        u,v = (tr[:3,:3].T@(p-tr[:3,3]) for p in (a,b))
        walls = mount.slabs(link)
        gaps[link.name] = min(mount.segment_box(u,v,lo,hi) for lo,hi in walls)-radius
        if link.name in (joint.parent,joint.child):
            key,point = ("anchor",u) if link.name==joint.parent else ("lug",v)
            hosts[key] = dict(host=link.name,local_m=point.tolist(),
                              pin_center_to_material_m=min(mount.segment_box(point,point,lo,hi) for lo,hi in walls))
    return dict(tick=control["tick"],anchor_world_m=a.tolist(),lug_world_m=b.tolist(),attachment=hosts,tube_clearance_m=gaps,
                pin_distance_m=geom["pin_distance_m"],shoulder_assist_nm=float(torque@axis),spring_tension_n=geom["tension_n"],
                extra_transverse_moment_nm=float(np.linalg.norm(torque-baseline)))


def audit():
    control,rate,ref = map(io.pinned,(CONTROL,mount.RATE,mount.choice.MOTION))
    if (control["sources"]!=dict((mount.RATE,mount.choice.MOTION)) or control["candidate"]!=ref["candidate"]
            or control["spring_spec"]!=rate["selected"]["spec"]):
        raise ValueError("Unmatched stock or spring")
    spec = control["spring_spec"]
    radius = mount.choice.spring.properties(spec)["outer_diameter_m"]/2
    _,_,starts,_,_ = mount.motion.source.prepare()
    geo = cap.sim.source.transfer.wall
    rows = []
    for c,path,start in zip(control["rows"],ref["cases"],starts,strict=True):
        arm = geo.section_arm(start[0],mount.motion.deep.SECTION_MM)
        if (geo.properties(arm)["design_sha256"]!=ref["candidate"]["arm_sha256"] or c["donor"]!=path["donor"]
                or path["donor"]!=dict(identity=start[3],release_sha256=io.digest(start[2]))):
            raise ValueError("Changed parent trace or assembly")
        joint, = (j for j in arm.joints if j.name=="j2_shoulder")
        axis = np.asarray(joint.axis)/np.linalg.norm(joint.axis)
        offset = float(standoff(arm.link(joint.child),axis,radius))
        samples = [shifted(arm,joint,path["samples"][s["tick"]]["q_rad"],s,spec,offset) for s in c["samples"]]
        rows.append(dict(donor=c["donor"],positive_axial_offset_m=offset,samples=samples,
                         minimum_tube_clearance_m=min(min(s["tube_clearance_m"].values()) for s in samples)))
    selected = rate["selected"]
    return dict(schema="daedalus.grating_spring_standoff.v1",sources=dict((CONTROL,mount.RATE,mount.choice.MOTION)),
                design=ref["candidate"],spring_spec=spec,allowance_m=ALLOWANCE_M,rows=rows,
                remaining_mass_for_ends_and_mounts_kg=selected["additional_mass_allowance_kg"],
                original_ideal_motion_torque_margin_nm=selected["worst"]["margin_nm"],
                max_adverse_added_gravity_first_moment_kg_m=selected["worst"]["margin_nm"]/9.80665,
                installed_qualification=None,scope="One shared positive shoulder-axis translation: maximum upper-arm stock projection "
                "plus capsule radius and 1 mm illustrative allowance. Nine prescribed knots per donor. Existing stock only. "
                "Pin-to-stock distances are required spans; brackets, bores, housing and hook geometry are absent. The added "
                "moment is a bearing/bracket load increment; no allowable is available. First-moment budget addresses gravity "
                "only; dynamic inertia and tolerances remain unknown.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
