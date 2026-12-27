"""Map one declared two-pin shoulder installation to the analytic hollow stock CAD."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_grating_spring_motion as motion
from . import embodiment_grating_spring_rate_choice as choice

io = motion.io
RATE = ("embodiment-grating-spring-rate-choice-v1.json","eb3ad08d1d6b39116bcea322dc1552822e61b1b8103664fc65a4079ca8879b9f")


def segment_box(a,b,lo,hi):
    """Minimum Euclidean distance: squared distance is quadratic between slab crossings."""
    a,b,lo,hi = map(np.asarray,(a,b,lo,hi))
    v = b-a
    cuts = {0.,1.}
    for i,step in enumerate(v):
        if step:
            cuts.update(float(t) for t in ((lo[i]-a[i])/step,(hi[i]-a[i])/step) if 0<t<1)
    cuts = sorted(cuts)
    candidates = list(cuts)
    for left,right in zip(cuts,cuts[1:]):
        mid = a+.5*(left+right)*v
        active = (mid<lo)|(mid>hi)
        slope = v[active]
        denom = slope@slope
        if denom:
            bound = np.clip(mid,lo,hi)
            t = -(a-bound)[active]@slope/denom
            candidates.append(np.clip(t,left,right))
    return min(float(np.linalg.norm((p:=a+t*v)-np.clip(p,lo,hi))) for t in candidates)


def slabs(link):
    """Four solids exactly covering the stock extruded in geometry/cad_export/hollow_rect.py."""
    s = link.genome.section
    y,z,t,l = s.outer_height_m/2,s.outer_width_m/2,s.wall_thickness_m,link.length_m
    return [([0,-y,-z],[l,-y+t,z]),([0,y-t,-z],[l,y,z]),
            ([0,-y+t,-z],[l,y-t,-z+t]),([0,-y+t,z-t],[l,y-t,z])]


def placed(arm,q,spec):
    pose = forward_kinematics(arm,q)
    idx,j = next((i,j) for i,j in enumerate(arm.actuated_joints()) if j.name=="j2_shoulder")
    axis = pose.joint_axes[j.name]
    origin = pose.joint_origins[j.name]
    frame = pose.link_transforms[j.parent]@j.origin_transform()
    local_axis = np.asarray(j.axis)/np.linalg.norm(j.axis)
    ex = np.array([1.,0.,0.])-local_axis*local_axis[0]
    if np.linalg.norm(ex)<1e-10:
        raise ValueError("Shoulder axial direction leaves local x undefined")
    ex /= np.linalg.norm(ex)
    x = frame[:3,:3]@ex
    y = np.cross(axis,x)
    ax,ay = spec["anchor_xy_m"]
    anchor = origin+ax*x+ay*y
    lug = origin+spec["lug_radius_m"]*(pose.link_transforms[j.child][:3,:3]@ex)
    spring = choice.spring.at_angle(q[idx],spec)
    if not math.isclose(math.dist(anchor,lug),spring["pin_distance_m"],abs_tol=1e-12,rel_tol=0):
        raise ValueError("Installed mapping changed pin length")
    support = np.cross(lug-origin,(anchor-lug)/np.linalg.norm(anchor-lug))@axis
    if not math.isclose(support,spring["signed_moment_arm_m"],abs_tol=1e-12,rel_tol=0):
        raise ValueError("Installed mapping changed torque sign")
    radius = choice.spring.properties(spec)["outer_diameter_m"]/2
    gaps = {}
    hosts = {}
    for link in arm.links:
        tr = pose.link_transforms[link.name]
        a,b = (tr[:3,:3].T@(point-tr[:3,3]) for point in (anchor,lug))
        walls = slabs(link)
        d = min(segment_box(a,b,l,h) for l,h in walls)
        gaps[link.name] = d-radius
        if link.name in (j.parent,j.child):
            name,point = ("anchor",a) if link.name==j.parent else ("lug",b)
            hosts[name] = dict(host=link.name,local_m=point.tolist(),pin_center_to_material_m=min(segment_box(point,point,l,h) for l,h in walls))
    return dict(anchor_world_m=anchor.tolist(),lug_world_m=lug.tolist(),attachment=hosts,
                tube_clearance_m=gaps,envelope_overlap=[k for k,v in gaps.items() if v<0])


def audit():
    rate,ref = map(io.pinned,(RATE,choice.MOTION))
    if rate["sources"].get(choice.MOTION[0])!=choice.MOTION[1] or not rate["selected"]["all_torque_samples_pass"]:
        raise ValueError("Invalid spring rate or motion")
    spec = rate["selected"]["spec"]
    _,_,starts,_,_ = motion.source.prepare()
    geo = motion.source.relay.sim.source.transfer.wall
    rows = []
    for start,c in zip(starts,ref["cases"],strict=True):
        donor,_,state,ident = start
        arm = geo.section_arm(donor,motion.deep.SECTION_MM)
        if (geo.properties(arm)["design_sha256"] != ref["candidate"]["arm_sha256"]
                or c["donor"]!=dict(identity=ident,release_sha256=io.digest(state))):
            raise ValueError("Changed redesigned stock or reference source")
        samples = [dict(tick=s["tick"],**placed(arm,s["q_rad"],spec)) for s in c["samples"] if s["stock_pairs"] is not None]
        if [s["tick"] for s in samples]!=list(range(0,65,8)):
            raise ValueError("Missing reference CAD knots")
        rows.append(dict(donor=c["donor"],samples=samples,full_tube_clear=all(min(s["tube_clearance_m"].values())>0 for s in samples)))
    return dict(schema="daedalus.grating_spring_mount.v1",sources=dict((RATE,choice.MOTION)),candidate=ref["candidate"],
                mapping="Shoulder origin plane, zero axial stand-off, projected unloaded child +x as radial zero, right-handed about the joint.",
                spring_spec=spec,rows=rows,verified_pin_interfaces=None,installed_feasibility=None,
                scope="Signed clearance equals centerline-to-stock distance minus conservative full-length capsule radius; negative values "
                      "signify envelope overlap rather than B-rep penetration depth. End fittings, hooks, drive housing, pin bores, brackets "
                      "and actual wire surfaces are absent. Pin-to-material distances are lower bounds on required attachment reach. "
                      "Nine prescribed configurations per donor; no swept or dynamic qualification.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
