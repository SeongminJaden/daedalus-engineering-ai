"""Local floor-constrained endpoint IK for a translated manipulator base."""
from fractions import Fraction
import math

import numpy as np
from scipy.optimize import minimize

from core.assembly import forward_kinematics, gravity_vector
from core.assembly.kinematics import supporting_joints


def _attachment_orientation_bound(target, rotation, corners, threshold, tolerance, position_tolerance, up):
    """Independent best-case height of each corner within a frame rotation cap."""
    worst = angular = None
    for name,vertices in corners.items():
        for vertex in vertices:
            world = rotation@vertex
            radius = float(np.linalg.norm(world))
            vertical = float(world@up)
            polar = math.atan2(float(np.linalg.norm(np.cross(up,world))),vertical)
            projection = radius*math.cos(max(0.,polar-tolerance))
            origin_height = float(up@target)
            bound = origin_height+position_tolerance+projection
            guard = 64*np.finfo(float).eps*max(1.,radius,abs(threshold),abs(origin_height),position_tolerance)
            upper = math.nextafter(bound+guard,math.inf)
            needed = threshold-origin_height-position_tolerance-guard
            if radius < needed:
                angle_lower = None  # Even an unrestricted rotation cannot clear this corner.
            elif radius and needed > -radius:
                angle_lower = max(0.,math.nextafter(polar-math.acos(min(1.,needed/radius)),0.)-64*np.finfo(float).eps)
            else:
                angle_lower = 0.
            if angular is None or (angular["minimum_required_angle_rad"] is not None and
                                   (angle_lower is None or angle_lower > angular["minimum_required_angle_rad"])):
                angular = dict(attachment=name,corner_tool_m=list(vertex),minimum_required_angle_rad=angle_lower,
                               excluded_even_at_pi=angle_lower is None)
            if worst is None or upper < worst["guarded_maximum_height_m"]:
                worst = dict(attachment=name,corner_tool_m=list(vertex),original_polar_angle_rad=polar,
                             maximum_height_m=bound,roundoff_guard_m=guard,guarded_maximum_height_m=upper,
                             minimum_shortfall_m=max(0.,threshold-upper))
    excludes = worst is not None and worst["guarded_maximum_height_m"] < threshold
    return dict(excludes_orientation_tolerance=excludes,limiting_corner=worst,necessary_angle_witness=angular)


def _floor_groups(link_corners,attachment_corners):
    groups = [("tool_tip","tool",None,[(0.,0.,0.)])]
    groups.extend(("link",name,name,points) for name,points in link_corners.items())
    groups.extend(("attachment",name,None,points) for name,points in attachment_corners.items())
    return [(kind,name,link,np.asarray(points)) for kind,name,link,points in groups]


def _revolute_floor_radius(arm,groups):
    """Bound the sum of lengths of all rotated translation vectors for any corner."""
    joints = arm.ordered_joints()
    if (len(joints)!=6 or any(j.type.value!="revolute" for j in joints) or
            any(b.parent!=a.child for a,b in zip(joints,joints[1:]))):
        raise ValueError("Continuous clearance requires the serial six-revolute-joint arm")
    translations = math.fsum(math.hypot(*j.origin_transform()[:3,3]) for j in joints[1:])
    tool_offset = np.array((arm.tip_link().length_m+arm.tool_offset_m,0.,0.))
    radius = max(math.hypot(*(p if link else p+tool_offset)) for _,_,link,points in groups for p in points)
    return translations+radius


def _tracking_chord(radius,error,projection):
    return 2*radius*math.sin(min(error,math.pi)/2)*projection


def _tracking_lower(nominal,loss):
    return math.nextafter(nominal-loss-64*math.ulp(1.)*loss,-math.inf) if loss else nominal


def _tracking_scale_sizing(report,adjustable=None):
    from .backlash_sweep import _greatest_accepted

    segments = report["segments"]
    threshold = report["required_height_m"]
    def location(row):
        return {key:row[key] for key in ("start","end","intervals")}

    rows = report["tracking_allowance"]["by_joint"]
    adjustable = list(rows) if adjustable is None else list(adjustable)
    info = dict(adjustable_joints=adjustable,fixed_joints=[name for name in rows if name not in adjustable])
    if report["continuous_status"]!="bounded_clear":
        return dict(info,status=report["continuous_status"],maximum_scale=None,
                    blocking_segments=[dict(location(r),status=r["continuous_bound"]["status"])
                        for r in segments if r["continuous_bound"]["status"]!="bounded_clear"])
    nominal = min(r["continuous_bound"]["lower_height_m"] for r in segments)
    witnesses = [location(r) for r in segments if r["continuous_bound"]["lower_height_m"]==nominal]

    def evaluate(scale):
        # Round each requested scaled specification outward for a safe forward replay.
        errors,losses = {},[]
        for name,row in rows.items():
            error = row["max_abs_error_rad"]
            if name in adjustable:
                exact = Fraction(error)*Fraction(scale)
                rounded = float(exact)
                error = math.nextafter(rounded,math.inf) if rounded<exact else rounded
            errors[name] = error
            losses.append(_tracking_chord(row["radius_bound_m"],error,row["vertical_projection_bound"]))
        loss = math.fsum(losses)
        return errors,loss,_tracking_lower(nominal,loss)

    _,fixed_loss,fixed_lower = evaluate(0.)
    info.update(fixed_height_loss_bound_m=fixed_loss,fixed_only_lower_height_m=fixed_lower,
                fixed_only_headroom_m=fixed_lower-threshold,minimum_nominal_segments=witnesses)
    if fixed_lower<threshold:
        return dict(info,status="fixed_allowance_exceeds_budget",maximum_scale=None)
    scale = (1. if report["tracking_status"]=="bounded_clear" else
             _greatest_accepted(1.,lambda s:evaluate(s)[2]>=threshold))
    errors,loss,lower = evaluate(scale)
    return dict(info,status="full_request" if scale==1. else "limited",maximum_scale=scale,
                scaled_max_abs_errors_rad=errors,total_height_loss_bound_m=loss,
                replay_lower_height_m=lower,replay_headroom_m=lower-threshold)


def joint_corner_radii(arm,groups):
    """Configuration-independent distances between each joint axis and downstream corners."""
    joints = arm.ordered_joints()
    translations = [math.hypot(*j.origin_transform()[:3,3]) for j in joints]
    tool_offset = np.array((arm.tip_link().length_m+arm.tool_offset_m,0.,0.))
    child_index = {j.child:i for i,j in enumerate(joints)}
    radii = [0.]*len(joints)
    for _,_,link,points in groups:
        last = child_index[link] if link else len(joints)-1
        local = points if link else points+tool_offset
        axis = np.asarray(joints[last].axis,dtype=float)
        axis /= np.linalg.norm(axis)
        # Points on this joint's own child rotate around its known local axis.
        radial = max(math.hypot(*p) for p in np.cross(local,axis))
        radii[last] = max(radii[last],radial)
        reach = max(math.hypot(*p) for p in local)
        for i in reversed(range(last)):
            reach += translations[i+1]
            radii[i] = max(radii[i],reach)
    return radii


def _tracking_height_loss(arm,groups,errors):
    """Sum one-joint chord bounds while holding all other perturbed coordinates fixed."""
    joints = arm.ordered_joints()
    radii = joint_corner_radii(arm,groups)
    base_axis = joints[0].origin_transform()[:3,:3] @ np.asarray(joints[0].axis)
    base_axis /= np.linalg.norm(base_axis)
    base_projection = math.hypot(*np.cross(-gravity_vector(1.),base_axis))
    rows = {}
    for i,(joint,error,radius) in enumerate(zip(joints,errors,radii,strict=True)):
        projection = base_projection if i==0 else 1.
        loss = _tracking_chord(radius,error,projection)
        rows[joint.name] = dict(max_abs_error_rad=error,radius_bound_m=radius,
                                vertical_projection_bound=projection,height_loss_bound_m=loss)
    return dict(by_joint=rows,total_height_loss_bound_m=math.fsum(r["height_loss_bound_m"] for r in rows.values()))


def tracking_joint_travel(arm,layout,segments,errors):
    """Extrema of a joint-linear command plus independent signed tracking error."""
    poses = layout["endpoint_ik"]["poses"]
    accepted = set(layout["accepted_poses"])
    missing,by_joint,margins = [],{},{}
    for start,end,_ in segments:
        unavailable = [p for p in (start,end) if p not in accepted]
        if unavailable:
            missing.append(dict(start=start,end=end,unavailable_poses=unavailable))
        for endpoint,pose in (("start",start),("end",end)):
            if pose not in accepted:
                continue
            q = poses[pose]["solution_angles_rad"]
            for joint,angle,error in zip(arm.actuated_joints(),q,errors,strict=True):
                for side,limit,sign in (("lower",joint.lower_limit,-1),("upper",joint.upper_limit,1)):
                    if limit is None:
                        continue
                    actual = Fraction(angle)+sign*Fraction(error)
                    margin = sign*(Fraction(limit)-actual)
                    if joint.name not in margins or margin<margins[joint.name]:
                        margins[joint.name] = margin
                        by_joint[joint.name] = dict(joint=joint.name,start=start,end=end,endpoint=endpoint,pose=pose,
                            nominal_rad=angle,signed_error_rad=sign*error,extreme_angle_rad=float(actual),
                            limit_side=side,limit_rad=limit,headroom_rad=float(margin))
    worst = by_joint[min(margins,key=margins.get)] if margins else None
    violated = any(value<0 for value in margins.values())
    return dict(status="travel_violation" if violated else "unassessed" if missing else "bounded_clear",
                governing=worst,by_joint=by_joint,unassessed_segments=missing,
                counterexample=worst if violated else None)


def joint_segment_samples(a,b,intervals):
    for index in range(intervals+1):
        fraction = index/intervals
        q = a if index==0 else b if index==intervals else (1-fraction)*a+fraction*b
        yield index,fraction,q


def sampled_segment_floor(arm,layout,segments,link_corners,attachment_corners,lift_m,threshold,*,continuous=False,tracking_errors=None,size_tracking_scale=False,scale_joints=None):
    """Evaluate a finite joint-linear grid between the accepted endpoint IK solutions."""
    groups = _floor_groups(link_corners,attachment_corners)
    up = -gravity_vector(1.)
    poses = layout["endpoint_ik"]["poses"]
    accepted = set(layout["accepted_poses"])
    radius = _revolute_floor_radius(arm,groups) if continuous else None
    tracking = _tracking_height_loss(arm,groups,tracking_errors) if tracking_errors is not None else None
    results = []
    for start,end,intervals in segments:
        entry = dict(start=start,end=end,intervals=intervals)
        unavailable = [name for name in (start,end) if name not in accepted]
        if unavailable:
            if continuous:
                entry["continuous_bound"] = dict(status="unassessed")
            if tracking is not None:
                entry["tracking_bound"] = dict(status="unassessed")
            results.append(dict(entry,status="unassessed",unavailable_poses=unavailable))
            continue
        a,b = (np.asarray(poses[name]["solution_angles_rad"]) for name in (start,end))
        minimum = None
        for index,fraction,q in joint_segment_samples(a,b,intervals):
            pose = forward_kinematics(arm,q)
            for kind,name,link,points in groups:
                frame = pose.link_transforms[link] if link else pose.tool
                heights = (points@frame[:3,:3].T+frame[:3,3]+lift_m*up)@up
                i = int(np.argmin(heights))
                height = float(heights[i])
                if minimum is None or height<minimum["height_m"]:
                    minimum = dict(height_m=height,headroom_m=height-threshold,sample=index,fraction=fraction,
                                   kind=kind,name=name,local_point_m=points[i].tolist(),angles_rad=q.tolist())
        if continuous:
            angular_sum = math.fsum(abs(float(y)-float(x)) for x,y in zip(a,b))
            error = radius*(angular_sum/intervals)**2/8
            # Guard the fixed short chain's binary64 FK, projections and subtraction.
            base = math.hypot(*arm.ordered_joints()[0].origin_transform()[:3,3])
            guard = 256*math.ulp(1.)*(1+radius+base+abs(lift_m)+abs(threshold)+error)*(1+angular_sum)
            lower = math.nextafter(minimum["height_m"]-error-guard,-math.inf)
            entry["continuous_bound"] = dict(status="sampled_violation" if minimum["headroom_m"]<0 else
                "bounded_clear" if lower>=threshold else "inconclusive",radius_bound_m=radius,
                summed_joint_change_rad=angular_sum,interpolation_error_m=error,roundoff_guard_m=guard,
                lower_height_m=lower,lower_headroom_m=lower-threshold)
            if tracking is not None:
                loss = tracking["total_height_loss_bound_m"]
                robust = _tracking_lower(lower,loss)
                entry["tracking_bound"] = dict(status="sampled_violation" if minimum["headroom_m"]<0 else
                    "bounded_clear" if robust>=threshold else "inconclusive",
                    lower_height_m=robust,lower_headroom_m=robust-threshold)
        results.append(dict(entry,status="sampled_clear" if minimum["headroom_m"]>=0 else "sampled_violation",
                            samples=intervals+1,minimum=minimum))
    statuses = {row["status"] for row in results}
    status = "sampled_violation" if "sampled_violation" in statuses else "unassessed" if "unassessed" in statuses else "sampled_clear"
    report = dict(status=status,required_height_m=threshold,segments=results)
    for enabled,field in ((continuous,"continuous"),(tracking is not None,"tracking")):
        if enabled:
            statuses = {row[field+"_bound"]["status"] for row in results}
            report[field+"_status"] = next(key for key in ("sampled_violation","unassessed","inconclusive","bounded_clear")
                                          if key in statuses)
    if tracking is not None:
        report["tracking_allowance"] = tracking
        if size_tracking_scale or scale_joints is not None:
            report["tracking_scale_sizing"] = _tracking_scale_sizing(report,scale_joints)
    return report


def floor_aware_endpoints(arm, original, reach, link_corners, attachment_corners, threshold, orientation_tolerance_rad=None):
    joints = arm.actuated_joints()
    bounds = [(joint.lower_limit,joint.upper_limit) for joint in joints]
    up = -gravity_vector(1.)
    lift = up*reach["mount_lift_m"]
    groups = _floor_groups(link_corners,attachment_corners)
    groups = [(kind,name,link,np.asarray(points),
               [joint.name in supporting_joints(arm,link) if link else True for joint in joints])
              for kind,name,link,points in groups]
    labels = [(kind,name,point.tolist()) for kind,name,_,points,_ in groups for point in points]
    rows = {}
    for name, source in reach["poses"].items():
        if source["status"] == "joint_travel_exceeded":
            rows[name] = dict(status="joint_travel_exceeded")
            continue
        target = np.asarray(source["target_world_m"])
        rotation = forward_kinematics(original,source["seed_angles_rad"]).tool[:3,:3]
        seed = np.asarray(source["solution_angles_rad"])
        cached_q, cached = None, None

        def evaluate(q):
            nonlocal cached_q,cached
            if cached_q is not None and np.array_equal(cached_q,q):
                return cached
            pose = forward_kinematics(arm,q)
            axes = np.array([pose.joint_axes[j.name] for j in joints])
            origins = np.array([pose.joint_origins[j.name] for j in joints])
            tip = pose.tool_position()
            position_jac = np.cross(axes,tip-origins).T
            heights, gradients = [], []
            for _,_,link,points,mask in groups:
                frame = pose.link_transforms[link] if link else pose.tool
                world = points@frame[:3,:3].T+frame[:3,3]
                heights.extend((world+lift)@up)
                gradients.extend((np.cross(axes,world[:,None,:]-origins)@up)*mask)
            rot = pose.tool[:3,:3]
            # Squared Frobenius distance is monotone in frame-angle error on [0,pi].
            cost = .5*np.sum((rot-rotation)**2)
            grad = axes@np.sum(np.cross(rot.T,(rot-rotation).T),axis=0)
            cached = (cost,grad,tip+lift-target,position_jac,np.array(heights),np.array(gradients),rot)
            cached_q = np.array(q,copy=True)
            return cached

        def assess(q):
            cost,_,delta,_,heights,_,rot = evaluate(q)
            i = int(np.argmin(heights))
            kind,body,corner = labels[i]
            error = float(np.linalg.norm(delta))
            height = float(heights[i])
            feasible = error <= reach["position_tolerance_m"] and height >= threshold and arm.within_limits(q,tol=0.)
            # atan2 retains resolution near zero and pi.
            relative = rotation.T@rot
            sine = np.linalg.norm([relative[2,1]-relative[1,2],relative[0,2]-relative[2,0],relative[1,0]-relative[0,1]])/2
            angle = math.atan2(sine,(np.trace(relative)-1)/2)
            return dict(status="recovered" if feasible else "unresolved",solution_angles_rad=q.tolist(),
                        position_residual_m=error,orientation_deviation_rad=angle,minimum_height_m=height,
                        floor_headroom_m=height-threshold,within_joint_limits=arm.within_limits(q,tol=0.),
                        minimum_witness=dict(kind=kind,name=body,local_point_m=corner),
                        target_world_m=target.tolist(),achieved_world_m=(target+delta).tolist())

        initial = assess(seed)
        constraints = [dict(type="eq",fun=lambda q:evaluate(q)[2],jac=lambda q:evaluate(q)[3]),
                       dict(type="ineq",fun=lambda q:evaluate(q)[4]-threshold-1e-10,jac=lambda q:evaluate(q)[5])]
        trial = minimize(lambda q:evaluate(q)[:2],seed,jac=True,method="SLSQP",bounds=bounds,constraints=constraints,
                         options=dict(maxiter=100,ftol=1e-12))
        final = assess(trial.x)
        if initial["status"]=="recovered" and (final["status"]!="recovered" or
                initial["orientation_deviation_rad"] < final["orientation_deviation_rad"]):
            final = initial
        final.update(solver_iterations=int(trial.nit),solver_success=bool(trial.success))
        if orientation_tolerance_rad is not None and attachment_corners:
            final["attachment_orientation_bound"] = _attachment_orientation_bound(
                target,rotation,attachment_corners,threshold,orientation_tolerance_rad,reach["position_tolerance_m"],up)
        rows[name] = final
    result = dict(required_height_m=threshold,position_tolerance_m=reach["position_tolerance_m"],max_iterations=100,
                poses=rows,all_endpoints_recovered=all(r["status"]=="recovered" for r in rows.values()),
                unresolved_poses=[name for name,r in rows.items() if r["status"]=="unresolved"],
                invalid_stroke_poses=[name for name,r in rows.items() if r["status"]=="joint_travel_exceeded"])

    if orientation_tolerance_rad is not None:
        accepted, exceeded, unevaluated = [], [], []
        for name,row in rows.items():
            if row["status"] != "recovered":
                unevaluated.append(name)
                row["orientation_gate"] = dict(status="no_recovered_position",accepted=False)
                continue
            spare = orientation_tolerance_rad-row["orientation_deviation_rad"]
            passes = spare >= 0
            (accepted if passes else exceeded).append(name)
            row["orientation_gate"] = dict(status="within_tolerance" if passes else "witness_exceeds_tolerance",
                                          accepted=passes,headroom_rad=spare)
        excluded = [name for name,row in rows.items() if row.get("attachment_orientation_bound",{}).get("excludes_orientation_tolerance")]
        result["orientation_gate"] = dict(tolerance_rad=orientation_tolerance_rad,accepted_poses=accepted,
                                         geometrically_excluded_by_attachment=excluded,
                                         over_tolerance_without_geometric_exclusion=[name for name in exceeded if name not in excluded],
                                         witness_exceeds_poses=exceeded,unevaluated_poses=unevaluated,
                                         all_endpoints_accepted=len(accepted)==len(rows))
    return result
