"""Sampled separating-axis test for specified rectangular link envelopes."""
from itertools import product
import math

import numpy as np

from core.assembly import forward_kinematics
from core.assembly.frames import rotation_about_axis
from .endpoint_floor_ik import joint_corner_radii, joint_segment_samples, _tracking_chord, _tracking_lower


def box_projection_margin(center_a,axes_a,half_a,center_b,axes_b,half_b):
    """Largest signed projection gap over face normals and edge cross products."""
    delta = center_b-center_a
    crossed = np.cross(axes_a.T[:,None,:],axes_b.T[None,:,:]).reshape(9,3)
    lengths = np.linalg.norm(crossed,axis=1)
    stable = lengths > math.sqrt(np.finfo(float).eps)
    directions = np.vstack((axes_a.T,axes_b.T,crossed[stable]/lengths[stable,None]))
    radii = np.abs(directions@axes_a)@half_a + np.abs(directions@axes_b)@half_b
    gaps = np.abs(directions@delta)-radii
    i = int(np.argmax(gaps))
    gap = float(gaps[i])
    guard = 128*math.ulp(1.)*(1+np.linalg.norm(center_a)+np.linalg.norm(center_b)+np.sum(half_a)+np.sum(half_b))
    if gap>guard:
        status = "separated"
    elif gap < -guard and not np.any((lengths>0)&~stable):
        status = "envelope_overlap"
    else:
        status = "contact_or_unresolved"
    return dict(status=status,projection_margin_m=gap,axis_world=directions[i].tolist(),roundoff_guard_m=float(guard))


def _point_pair_witness(box_a,box_b,*,include_midpoints=False):
    """A feasible point on each box gives an upper bound on box distance."""
    signs = np.array(list(product((-1.,0.,1.) if include_midpoints else (-1.,1.),repeat=3)))
    best = None
    for source,target,reverse in ((box_a,box_b,False),(box_b,box_a,True)):
        c,r,h = source
        corners = (signs*h)@r.T+c
        c,r,h = target
        local = np.clip((corners-c)@r,-h,h)
        points = local@r.T+c
        distances = np.linalg.norm(corners-points,axis=1)
        i = int(np.argmin(distances))
        if best is None or distances[i]<best["point_distance_m"]:
            a,b = (points[i],corners[i]) if reverse else (corners[i],points[i])
            best = dict(point_distance_m=float(distances[i]),point_a_base_m=a.tolist(),point_b_base_m=b.tolist())
    return best


def _support_gap_witness(box_a,box_b,points,sat):
    """Project both complete boxes on the feasible pair's direction."""
    guard = sat["roundoff_guard_m"]
    base = dict(sat,projection_source="sat",sat_projection_margin_m=sat["projection_margin_m"])
    distance = points["point_distance_m"]
    if distance<=2*guard:
        return base
    axis = (np.asarray(points["point_b_base_m"])-points["point_a_base_m"])/distance
    ca,ra,ha = box_a
    cb,rb,hb = box_b
    gap = float(abs(axis@(cb-ca))-abs(axis@ra)@ha-abs(axis@rb)@hb)
    if gap-2*guard<=sat["projection_margin_m"]-guard:
        return base
    return dict(base,projection_source="point_pair_direction",projection_margin_m=gap,
                axis_world=axis.tolist(),roundoff_guard_m=2*guard,**points)


def unit_grasp_axis(direction):
    axis = np.asarray(direction,dtype=float)
    if axis.shape!=(3,) or not np.isfinite(axis).all() or not np.any(axis):
        raise ValueError("Grasp axis requires a finite nonzero tool direction")
    axis = axis/np.max(np.abs(axis))
    return axis/math.hypot(*axis)


def _grasp_loss(radius,translation,angle):
    rotation_loss = _tracking_chord(radius,angle,1.)
    return rotation_loss, math.fsum((translation,rotation_loss))


def _grasp_lower(row,translation,angle):
    _,loss = _grasp_loss(row["grasp"]["corner_radius_m"],translation,angle)
    chord = _tracking_lower(row["pre_grasp_signed_bound_m"],loss)
    if "pin_projection_gap_m" in row:
        projected = _tracking_lower(row["pin_projection_gap_m"],translation)
        return max(chord,projected)
    return chord


def _size_pin_cone(name,translation,records,missing,required):
    from .backlash_sweep import _greatest_accepted

    result = dict(scope="terminal_link_axial_projection",maximum_half_angle_rad=None,
                  fixed_translation_m=translation,attachment=name)
    rows = [row for row in records if row.get("grasp",{}).get("attachment")==name
            and "pin_projection_gap_m" in row]
    if missing or not rows:
        return dict(result,status="unassessed",unassessed_segments=missing),None
    # Every eligible row is the same rigid tool/terminal-link geometry.
    limiting = min(rows,key=lambda row:row["pin_projection_gap_m"])
    gap = limiting["pin_projection_gap_m"]
    corners = limiting["pin_cone_difference_corners_m"]
    guard = limiting["pin_cone_roundoff_guard_m"]
    result.update(rotation_axis_tool=limiting["grasp"]["rotation_axis_tool"],required_distance_m=required,
                  pair=limiting["pair"],start=limiting["start"],end=limiting["end"],
                  pin_projection_gap_m=gap,checked_segments=len(rows))

    def projected(corner,tilt):
        p,q = corner["axial_m"],corner["transverse_m"]
        # A negative aligned projection can reach its minimum inside the
        # tilt cone. This matters for reporting an already-overlapping projection.
        if p<0 and tilt>=math.atan2(q,-p):
            return -math.hypot(p,q)
        return p*math.cos(tilt)-q*math.sin(tilt)

    def replay(tilt):
        if tilt==0.:
            return _tracking_lower(gap,translation)
        signed = min(projected(corner,tilt) for corner in corners)
        return _tracking_lower(min(gap,math.nextafter(signed-guard,-math.inf)),translation)

    result["aligned_lower_distance_m"] = replay(0.)
    if result["aligned_lower_distance_m"]<required:
        return dict(result,status="aligned_projection_insufficient"),replay
    upper = math.pi/2
    angle = _greatest_accepted(upper,lambda tilt:replay(tilt)>=required)
    return dict(result,status="all_axis_lines" if angle==upper else "limited",
                maximum_half_angle_rad=angle,replay_lower_distance_m=replay(angle),
                limiting_difference_corner=min(corners,key=lambda corner:projected(corner,angle))),replay


def _station_tilt_upper(a,b,spacing):
    if not (a or b):
        return 0.
    total = a+b
    if math.isfinite(total):
        angle = math.atan2(total,spacing)
    else:
        angle = math.atan2(a/2+b/2,spacing/2)
    return min(math.pi/2,angle+4*math.ulp(angle))


def _pin_station_tolerances(cone,span,radius_a,radius_b):
    from sys import float_info
    from .backlash_sweep import _greatest_accepted

    def tilt(a,b,spacing=span):
        return _station_tilt_upper(a,b,spacing)

    actual = tilt(radius_a,radius_b)
    limit = cone["maximum_half_angle_rad"]
    output = dict(axial_span_m=span,radius_a_m=radius_a,radius_b_m=radius_b,
                  worst_case_half_angle_upper_rad=actual,allowable_half_angle_rad=limit,
                  passes=None,maximum_equal_radius_m=None,equal_diametric_zone_m=None,
                  minimum_axial_span_m=None,span_margin_m=None,minimum_span_replay_upper_rad=None,
                  span_sizing_status="unassessed")
    individual = {}
    for which,requested,fixed in (("a",radius_a,radius_b),("b",radius_b,radius_a)):
        row = dict(requested_radius_m=requested,fixed_opposite_radius_m=fixed,
                   maximum_radius_m=None,radius_margin_m=None,replay_upper_rad=None)
        individual[which] = row
        if limit is None:
            row["status"] = cone["status"]
        elif limit==math.pi/2:
            row["status"] = "unbounded"
        elif tilt(0.,fixed)>limit:
            row.update(status="fixed_radius_exceeds_cone",fixed_only_upper_rad=tilt(0.,fixed))
        else:
            maximum = _greatest_accepted(float_info.max,lambda r:tilt(r,fixed)<=limit)
            row.update(status="binary64_ceiling" if maximum==float_info.max else "finite_maximum",
                       maximum_radius_m=maximum,radius_margin_m=maximum-requested,
                       replay_upper_rad=tilt(maximum,fixed))
    output["individual_radius_sizing"] = individual
    scale_report = dict(status=cone["status"],maximum_scale=None,supported_radius_a_m=None,
                        supported_radius_b_m=None,replay_upper_rad=None)
    output["proportional_radius_sizing"] = scale_report
    if limit is None:
        return dict(output,status=cone["status"],span_sizing_status=cone["status"])
    passes = actual<=limit
    if passes:
        scale = 1.
    elif limit==0.:
        scale = 0.
    else:
        scale = _greatest_accepted(1.,lambda s:tilt(s*radius_a,s*radius_b)<=limit)
    scaled_a,scaled_b = scale*radius_a,scale*radius_b
    scale_report.update(status="full_request" if passes else "limited",maximum_scale=scale,
                        supported_radius_a_m=scaled_a,supported_radius_b_m=scaled_b,replay_upper_rad=tilt(scaled_a,scaled_b))
    output.update(status="supported" if passes else "exceeds_supported_cone",passes=passes,
                  angle_headroom_rad=limit-actual)
    if not (radius_a or radius_b) or limit==math.pi/2:
        output.update(span_sizing_status="any_positive_span",span_infimum_m=0.,span_margin_m=span)
    elif limit==0.:
        output["span_sizing_status"] = "no_finite_span"
    elif tilt(radius_a,radius_b,float_info.max)>limit:
        output["span_sizing_status"] = "no_representable_span"
    else:
        # The guarded angle decreases with increasing span. Step past the last
        # rejected binary64 span to replay the smallest accepted positive span.
        rejected = _greatest_accepted(float_info.max,lambda d:tilt(radius_a,radius_b,d)>limit)
        minimum = math.nextafter(rejected,math.inf)
        output.update(span_sizing_status="finite_minimum",minimum_axial_span_m=minimum,
                      minimum_span_replay_upper_rad=tilt(radius_a,radius_b,minimum),span_margin_m=span-minimum)
    if limit==math.pi/2:
        return dict(output,equal_radius_unbounded=True)
    equal = _greatest_accepted(float_info.max,lambda r:tilt(r,r)<=limit)
    output.update(maximum_equal_radius_m=equal,equal_radius_unbounded=False)
    if equal<=float_info.max/2:
        output["equal_diametric_zone_m"] = 2*equal
    else:
        output["diameter_exceeds_binary64"] = True
    return output


def _manufacturing_span(cone,nominal,radius_a,radius_b,tolerance,nominal_check):
    from fractions import Fraction
    from sys import float_info

    def directed_sum(a,b,up):
        exact = Fraction(a)+Fraction(b)
        if exact>float_info.max:
            return None
        value = float(exact)
        if up and value<exact:
            value = math.nextafter(value,math.inf)
        elif not up and value>exact:
            value = math.nextafter(value,-math.inf)
        return value

    shortest = directed_sum(nominal,-tolerance,False)
    result = dict(plus_minus_tolerance_m=tolerance,minimum_manufactured_span_m=shortest,
                  minimum_nominal_span_m=None,nominal_span_margin_m=None,passes=None,
                  worst_case_half_angle_upper_rad=None)
    status = nominal_check["span_sizing_status"]
    if status=="finite_minimum":
        minimum = directed_sum(nominal_check["minimum_axial_span_m"],tolerance,True)
        if minimum is None:
            status = "no_representable_nominal_span"
        else:
            result.update(minimum_nominal_span_m=minimum,nominal_span_margin_m=nominal-minimum)
    elif status=="any_positive_span":
        result.update(nominal_span_infimum_m=tolerance,nominal_span_margin_m=shortest)
    result["nominal_sizing_status"] = status
    if shortest<=0.:
        return dict(result,status="nonpositive_minimum_spacing",passes=False,individual_radius_sizing=None,proportional_radius_sizing=None)
    endpoint = _pin_station_tolerances(cone,shortest,radius_a,radius_b)
    return dict(result,status=endpoint["status"],passes=endpoint["passes"],
                worst_case_half_angle_upper_rad=endpoint["worst_case_half_angle_upper_rad"],
                individual_radius_sizing=endpoint["individual_radius_sizing"],proportional_radius_sizing=endpoint["proportional_radius_sizing"])


def _drawing_radii(increment,view,station,replay_gap,required,limit):
    from fractions import Fraction

    sized = view.get("proportional_radius_sizing")
    labels = ("a","b")
    if not sized or sized["maximum_scale"] is None:
        unavailable = dict(status=view["status"],usable=False)
        return dict(increment_m=increment,**unavailable,one_sided={label:dict(unavailable) for label in labels})
    step = Fraction(str(increment))
    span = view.get("minimum_manufactured_span_m",station[0])

    def replay(radii):
        angle = _station_tilt_upper(*radii,span)
        gap = replay_gap(angle)
        clearance = max(0.,gap)
        return dict(radius_a_m=radii[0],radius_b_m=radii[1],installed_span_m=span,
                    worst_case_half_angle_upper_rad=angle,signed_projected_gap_lower_m=gap,clearance_lower_m=clearance,
                    clearance_headroom_m=clearance-required,clearance_passes=angle<=limit and clearance>=required)

    def drawing(caps):
        # A None cap preserves the untouched input, even if it is off-grid.
        radii = list(station[1:])
        counts = [None,None]
        for i,cap in enumerate(caps):
            if cap is not None:
                counts[i] = Fraction(str(min(radii[i],cap)))//step
                radii[i] = float(counts[i]*step)
        evaluation = replay(radii)
        collapsed = [label for label,requested,r in zip(labels,station[1:],radii) if requested>0. and r==0.]
        status = "rounded_to_zero" if collapsed else ("supported" if evaluation["clearance_passes"] else "outside_clearance")
        return dict(increment_m=increment,ticks_a=counts[0],ticks_b=counts[1],zeroed_stations=collapsed,
                    status=status,usable=status=="supported",**evaluation)

    combined = drawing([sized["supported_radius_a_m"],sized["supported_radius_b_m"]])
    alternatives = {}
    for i,label in enumerate(labels):
        individual = view["individual_radius_sizing"][label]
        if individual["status"]=="fixed_radius_exceeds_cone":
            radii = list(station[1:])
            radii[i] = 0.
            alternatives[label] = dict(status=individual["status"],usable=False,fixed_only_replay=replay(radii))
        else:
            caps = [None,None]
            caps[i] = station[i+1] if individual["status"]=="unbounded" else individual["maximum_radius_m"]
            alternatives[label] = drawing(caps)
    combined["one_sided"] = alternatives
    return combined


def _station_clearance_report(cone,replay_gap,station,tolerance,required,increment=None):
    check = _pin_station_tolerances(cone,*station)
    views = [check]
    if tolerance is not None:
        check["manufacturing_span"] = _manufacturing_span(cone,*station,tolerance,check)
        views.append(check["manufacturing_span"])
    for view in views:
        angle = view["worst_case_half_angle_upper_rad"]
        gap = replay_gap(angle) if replay_gap is not None and angle is not None else None
        clearance = max(0.,gap) if gap is not None else None
        view.update(signed_projected_gap_lower_m=gap,clearance_lower_m=clearance,
                    clearance_headroom_m=clearance-required if clearance is not None else None)
        if increment is not None:
            view["drawing_radii"] = _drawing_radii(increment,view,station,replay_gap,required,cone["maximum_half_angle_rad"])
    return check


def _size_grasp_tolerance(uncertainties,records,required,missing,blocked,*,dimension="rotation"):
    from .backlash_sweep import _greatest_accepted

    results = {}
    for name,(translation,rotation) in uncertainties.items():
        rows = [r for r in records if r.get("grasp",{}).get("attachment")==name]
        if dimension=="scale":
            requested = 1.
            maximum_key = "maximum_scale"
            output = dict(requested_translation_m=translation,requested_rotation_rad=rotation,
                          supported_translation_m=None,supported_rotation_rad=None)
        elif dimension=="translation":
            requested = translation
            maximum_key = "maximum_translation_m"
            output = dict(fixed_rotation_rad=rotation,requested_translation_m=requested)
        else:
            requested = rotation
            maximum_key = "maximum_rotation_rad"
            output = dict(fixed_translation_m=translation,requested_rotation_rad=requested)
        output.update(required_distance_m=required)
        output[maximum_key] = None
        results[name] = output
        if missing:
            output.update(status="unassessed",unassessed_segments=missing)
            continue
        failed = [w for pair,w in blocked.items() if "attachment:"+name in pair]
        def governing(shift,angle):
            return min(((_grasp_lower(row,shift,angle),row) for row in rows),
                       key=lambda item:item[0])

        def replay(value):
            if dimension=="scale":
                return governing(value*translation,value*rotation)
            if dimension=="translation":
                return governing(value,rotation)
            return governing(translation,value)

        nominal,nominal_row = governing(0.,0.)
        fixed,limiting = replay(0.)
        output.update(fixed_only_lower_distance_m=max(0.,fixed),fixed_only_headroom_m=fixed-required)
        if failed or nominal<required:
            limiting = nominal_row
            output.update(status="pre_grasp_clearance_not_supported",sample_failures=failed)
        elif fixed<required:
            output["status"] = "fixed_rotation_exceeds_budget" if dimension=="translation" else "fixed_translation_exceeds_budget"
        else:
            maximum = (requested if replay(requested)[0]>=required else
                       _greatest_accepted(requested,lambda a:replay(a)[0]>=required))
            lower,limiting = replay(maximum)
            output.update(status="full_request" if maximum==requested else "limited",
                          replay_lower_distance_m=lower,replay_headroom_m=lower-required)
            output[maximum_key] = maximum
            if dimension=="scale":
                output.update(supported_translation_m=maximum*translation,supported_rotation_rad=maximum*rotation)
        output.update(corner_radius_m=limiting["grasp"]["corner_radius_m"],pre_grasp_signed_bound_m=limiting["pre_grasp_signed_bound_m"],
                      limiting_pair=limiting["pair"],start=limiting["start"],end=limiting["end"],
                      intervals=limiting["intervals"],sample=limiting["limiting_sample"]["sample"])
        for key in ("rotation_pivot_tool_m","rotation_axis_tool"):
            if key in limiting["grasp"]:
                output[key] = limiting["grasp"][key]
        if "pin_projection_gap_m" in limiting:
            output["pin_projection_gap_m"] = limiting["pin_projection_gap_m"]
    return results


def _grasp_shortfall(arm,record,bodies,required):
    """Try finite admitted grasp transforms at the segment's limiting sample."""
    grasp = record["grasp"]
    if not grasp["max_translation_m"] and not grasp["max_rotation_rad"]:
        return None
    att = "attachment:"+grasp["attachment"]
    link = next(name for name in record["pair"] if name!=att)
    _,center,half = bodies[att]
    pivot = np.asarray(grasp["rotation_pivot_tool_m"])
    _,offset,link_half = bodies[link]
    sample = record["limiting_sample"]
    pose = forward_kinematics(arm,sample["angles_rad"])
    r = pose.tool[:3,:3]
    frame = pose.link_transforms[link]
    link_axes = r.T@frame[:3,:3]
    link_center = r.T@(frame[:3,3]-pose.tool[:3,3])+link_axes@offset
    target = (link_center,link_axes,link_half)
    max_angle = math.nextafter(min(math.pi,grasp["max_rotation_rad"]),0.)
    axes = [np.asarray(grasp["rotation_axis_tool"])] if "rotation_axis_tool" in grasp else np.eye(3)
    trials = [(axes[0],0.)]
    if max_angle:
        trials.extend((axis,sign*max_angle) for axis in axes for sign in (1.,-1.))
    best = None
    for axis,angle in trials:
        rot = rotation_about_axis(axis,angle)[:3,:3]
        # Do this construction in tool axes so its reported translation norm
        # can be replayed directly against the stated grasp specification.
        # Rodrigues displacement avoids subtracting large nearly equal positions
        # for a remote pivot and a small angle.
        cross = np.cross(axis,center-pivot)
        center_shift = math.sin(angle)*cross+2*math.sin(angle/2)**2*np.cross(axis,cross)
        rotated_center = center+center_shift
        points = _point_pair_witness((rotated_center,rot,half),target,include_midpoints=True)
        local_a = np.clip(rot.T@(points["point_a_base_m"]-rotated_center),-half,half)
        local_b = np.clip(link_axes.T@(points["point_b_base_m"]-link_center),-link_half,link_half)
        a = rotated_center+rot@local_a
        b = link_center+link_axes@local_b
        direction = b-a
        length = math.hypot(*direction)
        shift = np.zeros(3)
        if length:
            amount = min(grasp["max_translation_m"],length)*(1-8*math.ulp(1.))
            shift = (direction/length)*amount
        if math.hypot(*shift)>grasp["max_translation_m"]:
            continue
        a += shift
        distance = math.dist(a,b)
        pivot_guard = 128*math.ulp(1.)*abs(angle)*math.hypot(*(center-pivot))
        upper = math.nextafter(distance+4*sample["roundoff_guard_m"]+pivot_guard,math.inf)
        if upper<required and (best is None or upper<best["upper_distance_m"]):
            best = dict(attachment=grasp["attachment"],link=link,start=record["start"],end=record["end"],
                sample=sample["sample"],intervals=record["intervals"],angles_rad=sample["angles_rad"],
                center_tool_m=center.tolist(),rotation_pivot_tool_m=pivot.tolist(),rotation_axis_tool=axis.tolist(),signed_rotation_rad=angle,
                translation_tool_m=shift.tolist(),attachment_point_from_box_center_m=local_a.tolist(),
                link_point_local_m=(offset+local_b).tolist(),attachment_point_tool_m=a.tolist(),link_point_tool_m=b.tolist(),
                point_distance_m=distance,upper_distance_m=upper,confirmed_shortfall_m=required-upper)
    return best


def _relative_radii(arm,bodies,pairs):
    joints = arm.ordered_joints()
    if len(joints)!=6 or any(j.type.value!="revolute" for j in joints) or any(
            b.parent!=a.child for a,b in zip(joints,joints[1:])):
        raise ValueError("Continuous box separation requires a serial six-revolute-joint chain")
    indices = {joint.child:i for i,joint in enumerate(joints)}
    result = {}
    for pair in pairs:
        def last_joint(body):
            frame = bodies[body][0]
            return indices[frame] if frame is not None else len(joints)-1
        proximal,distal = sorted(pair,key=last_joint)
        frame,center,half = bodies[distal]
        corners = center+np.array(list(product((-1.,1.),repeat=3)))*half
        radii = joint_corner_radii(arm,[("body",distal,frame,corners)])
        # Motion through the proximal frame cancels. A tool attachment and
        # the tip link share even the last joint, giving zero relative motion.
        result[pair] = [(i,joints[i].name,radii[i]) for i in range(last_joint(proximal)+1,last_joint(distal)+1)]
    return result


def sampled_self_interference(arm,layout,segments,pairs,*,continuous=False,tracking_errors=None,minimum_distance_m=None,attachment_boxes=None,grasp_uncertainties=None,grasp_pivots_m=None,grasp_axes=None,size_grasp_rotation=False,size_grasp_translation=False,size_grasp_scale=False,size_grasp_axis_cone=False,grasp_pin_stations_m=None,grasp_pin_span_tolerances_m=None,grasp_pin_clearance_reserves_m=None,grasp_pin_radius_increments_m=None):
    size_grasp_axis_cone = size_grasp_axis_cone or bool(grasp_pin_stations_m)
    continuous = continuous or tracking_errors is not None or grasp_uncertainties is not None
    pairs = [tuple(pair) for pair in pairs]
    bodies = {}
    for name in {n for pair in pairs for n in pair}:
        if name.startswith("attachment:"):
            geometry = (attachment_boxes or {})[name.removeprefix("attachment:")]
            bodies[name] = (None,np.asarray(geometry["center_tool_m"]),np.asarray(geometry["size_tool_m"])/2)
        else:
            link = arm.link(name)
            section = link.genome.section
            half = np.array((link.length_m,section.outer_height_m,section.outer_width_m))/2
            bodies[name] = (name,np.array((half[0],0.,0.)),half)
    axes = {name:unit_grasp_axis(direction) for name,direction in (grasp_axes or {}).items()}
    relative = _relative_radii(arm,bodies,pairs) if continuous else {}
    bounds,tracking_bounds = [],[]
    allowances = {}
    if tracking_errors is not None:
        for pair,joints in relative.items():
            errors = {name:dict(max_abs_error_rad=tracking_errors[i],radius_bound_m=radius,
                                chord_bound_m=_tracking_chord(radius,tracking_errors[i],1.))
                      for i,name,radius in joints}
            allowances[pair] = dict(relative_joint_errors=errors,
                tracking_displacement_bound_m=math.fsum(row["chord_bound_m"] for row in errors.values()))
    accepted = set(layout["accepted_poses"])
    poses = layout["endpoint_ik"]["poses"]
    minima,failures,missing = {},{},[]
    shortfall = None
    blocked_pairs = {}
    for start,end,intervals in segments:
        unavailable = [p for p in (start,end) if p not in accepted]
        if unavailable:
            missing.append(dict(start=start,end=end,unavailable_poses=unavailable))
            continue
        a,b = (np.asarray(poses[p]["solution_angles_rad"]) for p in (start,end))
        guarded_minima = {}
        for index,fraction,q in joint_segment_samples(a,b,intervals):
            pose = forward_kinematics(arm,q)
            boxes = {}
            for name,(frame_name,offset,half) in bodies.items():
                frame = pose.tool if frame_name is None else pose.link_transforms[frame_name]
                boxes[name] = (frame[:3,3]+frame[:3,:3]@offset,frame[:3,:3],half)
            for left,right in pairs:
                r = box_projection_margin(*boxes[left],*boxes[right])
                pair = (left,right)
                witness = dict(r,pair=list(pair),start=start,end=end,intervals=intervals,sample=index,
                               fraction=fraction,angles_rad=q.tolist())
                if pair not in minima or r["projection_margin_m"]<minima[pair]["projection_margin_m"]:
                    minima[pair] = witness
                if continuous:
                    distance_witness = witness
                    if minimum_distance_m is not None and minimum_distance_m>0:
                        points = _point_pair_witness(boxes[left],boxes[right])
                        distance_witness = _support_gap_witness(boxes[left],boxes[right],points,witness)
                        upper = math.nextafter(points["point_distance_m"]+2*r["roundoff_guard_m"],math.inf)
                        if upper<minimum_distance_m and (shortfall is None or upper<shortfall["upper_distance_m"]):
                            shortfall = dict(witness,**points,upper_distance_m=upper,
                                             confirmed_shortfall_m=minimum_distance_m-upper)
                    guarded = distance_witness["projection_margin_m"]-distance_witness["roundoff_guard_m"]
                    if pair not in guarded_minima or guarded<guarded_minima[pair][0]:
                        guarded_minima[pair] = (guarded,distance_witness)
                if r["status"]!="separated":
                    if size_grasp_rotation or size_grasp_translation or size_grasp_scale:
                        blocked_pairs.setdefault(pair,witness)
                    key = r["status"]
                    if key not in failures or r["projection_margin_m"]<failures[key]["projection_margin_m"]:
                        failures[key] = witness
        if continuous:
            for pair,(guarded,witness) in guarded_minima.items():
                contributing = {}
                for i,name,radius in relative[pair]:
                    angle = abs(float(b[i])-float(a[i]))/(2*intervals)
                    contributing[name] = dict(radius_bound_m=radius,max_to_sample_rad=angle,
                                               chord_bound_m=_tracking_chord(radius,angle,1.))
                loss = math.fsum(r["chord_bound_m"] for r in contributing.values())
                margin = math.nextafter(guarded-loss-128*math.ulp(1.)*loss,-math.inf)
                bounds.append(dict(pair=list(pair),start=start,end=end,intervals=intervals,
                    limiting_sample=witness,relative_joint_motion=contributing,
                    max_relative_displacement_m=loss,signed_separation_bound_m=margin,
                    lower_distance_m=max(0.,margin)))
                if tracking_errors is not None:
                    allowance = allowances[pair]
                    robust = _tracking_lower(margin,allowance["tracking_displacement_bound_m"])
                    tracking_bounds.append(dict(pair=list(pair),start=start,end=end,intervals=intervals,
                        limiting_sample=witness,nominal_signed_bound_m=margin,**allowance,
                        signed_separation_bound_m=robust,lower_distance_m=max(0.,robust)))
    grasp_bounds = []
    if grasp_uncertainties is not None:
        # Use the nominal-box tracking bound at the actual arm pose first.
        # The additional grasp perturbation is measured in the rigid tool frame.
        for record in (tracking_bounds if tracking_errors is not None else bounds):
            entry = dict(record)
            loss = 0.
            for body in record["pair"]:
                if not body.startswith("attachment:"):
                    continue
                name = body.removeprefix("attachment:")
                if name in grasp_uncertainties:
                    translation,angle = grasp_uncertainties[name]
                    _,center,half = bodies[body]
                    pivot = np.asarray((grasp_pivots_m or {}).get(name,center))
                    radius = math.hypot(*(np.abs(center-pivot)+half))
                    if name in axes:
                        corners = (center-pivot)+np.array(list(product((-1.,1.),repeat=3)))*half
                        perpendicular = max(math.hypot(*v) for v in np.cross(corners,axes[name]))
                        # Bound rounding of the normalized-axis cross products, including near-parallel corners.
                        radius = min(radius,math.nextafter(perpendicular+32*math.ulp(1.)*radius,math.inf))
                    if not math.isfinite(2*radius):
                        raise ValueError("Grasp corner displacement exceeds the finite coordinate range")
                    rotation_loss,loss = _grasp_loss(radius,translation,angle)
                    entry["grasp"] = dict(attachment=name,max_translation_m=translation,max_rotation_rad=angle,
                        center_tool_m=center.tolist(),rotation_pivot_tool_m=pivot.tolist(),corner_radius_m=radius,rotation_chord_m=rotation_loss)
                    if name in axes:
                        entry["grasp"]["rotation_axis_tool"] = axes[name].tolist()
                        tip = arm.tip_link()
                        if tip.name in record["pair"] and not relative[tuple(record["pair"])]:
                            # FK's tool frame is a pure X translation from the tip link.
                            _,tip_center,tip_half = bodies[tip.name]
                            tool_x = tip.length_m+arm.tool_offset_m
                            delta = center-tip_center+np.array([tool_x,0.,0.])
                            axis = axes[name]
                            gap = abs(axis@delta)-abs(axis)@(half+tip_half)
                            guard = 128*math.ulp(1.)*(1+abs(tool_x)+math.hypot(*center)+math.hypot(*tip_center)+sum(half+tip_half))
                            if size_grasp_axis_cone:
                                # Both boxes share tool axes. Their differences fill a
                                # box with the summed half sizes, oriented toward the pin.
                                sign = 1. if axis@delta>=0. else -1.
                                corners = sign*(delta+np.array(list(product((-1.,1.),repeat=3)))*(half+tip_half))
                                entry["pin_cone_difference_corners_m"] = [
                                    dict(oriented_tool_m=v.tolist(),axial_m=float(axis@v),
                                         transverse_m=math.hypot(*np.cross(axis,v))) for v in corners]
                                entry["pin_cone_roundoff_guard_m"] = guard
                            entry["pin_projection_gap_m"] = math.nextafter(gap-guard,-math.inf)
                            entry["pin_projection_after_translation_m"] = _tracking_lower(entry["pin_projection_gap_m"],translation)
            entry["pre_grasp_signed_bound_m"] = record["signed_separation_bound_m"]
            robust = entry["pre_grasp_signed_bound_m"]
            if "grasp" in entry:
                robust = _grasp_lower(entry,translation,angle)
            entry.update(grasp_displacement_bound_m=loss,signed_separation_bound_m=robust,lower_distance_m=max(0.,robust))
            grasp_bounds.append(entry)
    status = ("envelope_overlap" if "envelope_overlap" in failures else
              "contact_or_unresolved" if failures else "unassessed" if missing else "sampled_clear")
    report = dict(status=status,requested_pairs=[list(pair) for pair in pairs],minimum_by_pair=list(minima.values()),
                governing=min(minima.values(),key=lambda r:r["projection_margin_m"],default=None),
                failure_witnesses=failures,unassessed_segments=missing)
    for enabled,key,records in ((continuous,"continuous_separation",bounds),
                                (tracking_errors is not None,"tracking_separation",tracking_bounds),
                                (grasp_uncertainties is not None,"grasp_separation",grasp_bounds)):
        if enabled:
            limiting = min(records,key=lambda r:r["signed_separation_bound_m"],default=None)
            verdict = status if status!="sampled_clear" else (
                "bounded_clear" if limiting["signed_separation_bound_m"]>0 else "inconclusive")
            if minimum_distance_m is not None:
                for record in records:
                    record["requirement_headroom_m"] = record["lower_distance_m"]-minimum_distance_m
                if shortfall is not None and status!="envelope_overlap":
                    verdict = "sampled_clearance_violation"
                elif verdict=="bounded_clear" and limiting["lower_distance_m"]<minimum_distance_m:
                    verdict = "inconclusive"
            report[key] = dict(status=verdict,governing=limiting,segment_pair_bounds=records)
            if minimum_distance_m is not None:
                report[key].update(minimum_required_distance_m=minimum_distance_m,sampled_shortfall_witness=shortfall,
                                   requirement_headroom_m=limiting["requirement_headroom_m"] if limiting else None)
    if grasp_uncertainties is not None and minimum_distance_m is not None and minimum_distance_m>0:
        result = report["grasp_separation"]
        best = None
        if result["status"] in ("inconclusive","unassessed"):
            for row in grasp_bounds:
                if "grasp" not in row or row["lower_distance_m"]>=minimum_distance_m:
                    continue
                trial = _grasp_shortfall(arm,row,bodies,minimum_distance_m)
                if trial is not None and (best is None or trial["upper_distance_m"]<best["upper_distance_m"]):
                    best = trial
        result["grasp_shortfall_witness"] = best
        if best is not None:
            result["status"] = "witnessed_grasp_shortfall"
    for dimension,enabled in (("rotation",size_grasp_rotation),("translation",size_grasp_translation),("scale",size_grasp_scale)):
        if enabled:
            report[f"grasp_{dimension}_sizing"] = _size_grasp_tolerance(grasp_uncertainties,grasp_bounds,
                minimum_distance_m,missing,blocked_pairs,dimension=dimension)
    if size_grasp_axis_cone:
        cones = {}
        for name in axes:
            cone,replay_gap = _size_pin_cone(name,grasp_uncertainties[name][0],grasp_bounds,missing,minimum_distance_m)
            cones[name] = cone
            if name not in (grasp_pin_stations_m or {}):
                continue
            station = grasp_pin_stations_m[name]
            tolerance = (grasp_pin_span_tolerances_m or {}).get(name)
            increment = (grasp_pin_radius_increments_m or {}).get(name)
            check = _station_clearance_report(cone,replay_gap,station,tolerance,minimum_distance_m,increment)
            cone["pin_stations"] = check
            if name in (grasp_pin_clearance_reserves_m or {}):
                from fractions import Fraction
                reserve = grasp_pin_clearance_reserves_m[name]
                exact = Fraction(minimum_distance_m)+Fraction(reserve)
                required = minimum_distance_m+reserve
                if required<exact:
                    required = math.nextafter(required,math.inf)
                if not math.isfinite(required):
                    raise ValueError("Combined station clearance requirement exceeds the finite range")
                reserved,replay = _size_pin_cone(name,grasp_uncertainties[name][0],grasp_bounds,missing,required)
                stricter = _station_clearance_report(reserved,replay,station,tolerance,required,increment)
                stricter.update(requested_reserve_m=reserve,baseline_required_distance_m=minimum_distance_m,
                                effective_required_distance_m=required)
                check["clearance_reserve"] = stricter
        report["grasp_axis_cone_sizing"] = cones
    return report
