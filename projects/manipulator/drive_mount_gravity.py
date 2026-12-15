"""Incremental static holding demand from drive housings fixed to the parent links."""
import argparse
import csv
from decimal import Decimal, localcontext
from fractions import Fraction
import json
import math
import struct
from pathlib import Path

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian, transform_point
from core.materials import get_material
from core.assembly.payload import _rated_interval
from .arm import Section, build_arm, starting_sections
from .cable_bends import rounded_segments, rounded_box_clearance
from .payload import _sample_poses, _section_changes, _unique_names, load_waypoints
from .startup_drive_catalog import _running_curve
from .startup_torque import _changed_forearm_length, _motor_point, _shaft_curve_check, _rest_to_rest, _speed_bound


_GEOMETRY = ("length_change_m","outer_height_m","outer_width_m","nominal_wall_m")


def read_bom(path):
    with Path(path).open(encoding="utf-8",newline="") as stream:
        return list(csv.DictReader(stream))


def _arm_and_parts(rows,overrides=None):
    if len(rows)!=6:
        raise ValueError("Expected one BOM row for each of six joint drives")
    geometry = tuple(float(rows[0][k]) for k in _GEOMETRY)
    if not all(math.isfinite(v) for v in geometry):
        raise ValueError("BOM dimensions must be finite")
    delta,h,w,t = geometry
    sections = starting_sections()
    if overrides is not None:
        if not isinstance(overrides,dict) or "forearm" in overrides:
            raise ValueError("Optional section overrides must name non-forearm links")
        if overrides:
            updates = {}
            for key,vals in overrides.items():
                if not isinstance(vals,(list,tuple)) or len(vals)!=3:
                    raise ValueError("Each link section needs outer height, width and wall in metres")
                updates[key] = Section(*vals)
            _section_changes(sections,updates)
            sections.update(updates)
    forearm = Section(h,w,t)
    _section_changes(sections,{"forearm":forearm})
    arm = build_arm(sections|{"forearm":forearm})
    if arm.link("forearm").length_m+delta<=0:
        raise ValueError("Forearm length after the BOM change must be positive")
    arm = _changed_forearm_length(arm,delta)
    parts = {}
    for row in rows:
        axis = row["axis"]
        if (axis in parts or not row["drive"] or float(row["quantity"])!=1 or
                tuple(float(row[k]) for k in _GEOMETRY)!=geometry or
                row["layout"]!=rows[0]["layout"]):
            raise ValueError("BOM requires unique axes, quantity one and a common layout and geometry")
        parts[axis] = row["drive"]
    if set(parts)!={j.name for j in arm.actuated_joints()}:
        raise ValueError("BOM axes do not match the six-axis manipulator")
    return arm,parts,dict(zip(_GEOMETRY,geometry))


def _drive_identity(name):
    # BOM spreadsheet cells are escaped by the stock CSV exporter.
    if name.lstrip().startswith(("=","+","-","@","＝","＋","－","＠")) or name.startswith(("\t","\r","\n")):
        return "'"+name
    return name


def _payload_range(constraints,*,unit="payload_kg",box=None):
    slope_key = "workpiece_torque_nm_per_kg" if unit=="payload_kg" else "workpiece_torque_nm_per_m"
    known = [(key,row) for key,row in constraints.items() if row[2] is not None]
    missing = [dict(joint=k[0],pose=k[1]) for k,row in constraints.items() if row[2] is None]
    names = [key for key,_ in known]
    result = _rated_interval(names,[r[0] for _,r in known],[r[1] for _,r in known],
                             [r[2] for _,r in known],unit,nonnegative=unit=="payload_kg")
    def witness(key,edge):
        bias,slope,cap,criteria = constraints[key]
        sign = (1 if bias>0 else -1) if not slope else (1 if (slope>0)==(edge=="upper") else -1)
        if key[0]=="fixture_box":
            i = "xyz".index(key[1])
            return dict(criterion="fixture_box",axis=key[1],face="maximum" if sign>0 else "minimum",
                        coordinate_m=float(box[(3 if sign>0 else 0)+i]))
        placement = {}
        if len(key)>2:
            support_unit = "placement_torque_support_nm_per_kg" if unit=="payload_kg" else "placement_torque_support_nm"
            placement = dict(offset_tool_m=list(key[2]),**{support_unit:float(key[3])})
        return dict(**placement,joint=key[0],pose=key[1],rating_side="positive" if sign>0 else "negative",
                    fixed_torque_nm=float(bias),**{slope_key:float(slope)},output_cap_nm=float(cap),
                    limiting_criteria=criteria)
    return dict(status="unassessed" if missing and (box is None or result["feasible"]) else ("feasible" if result["feasible"] else "infeasible"),
                **{side+unit:None if missing else result[side+unit] for side in ("minimum_","maximum_")},
                lower_witnesses=[witness(k,"lower") for k in result["lower_limiting_joints"]],
                upper_witnesses=[witness(k,"upper") for k in result["upper_limiting_joints"]],
                constant_overloads=[witness(k,None) for k in result["constant_overloads"]],
                missing_ratings=missing)


def _fixture_box_study(box,reference,direction,modes):
    slabs = {}
    coincident = []
    for i,axis in enumerate("xyz"):
        lower,upper = Fraction(box[i]),Fraction(box[i+3])
        origin,slope = Fraction(reference[i]),Fraction(direction[i])
        slabs["fixture_box",axis] = (origin-(lower+upper)/2,slope,(upper-lower)/2,None)
        if not slope:
            for face,coordinate in (("minimum",lower),("maximum",upper)):
                if origin==coordinate:
                    coincident.append(dict(axis=axis,face=face,coordinate_m=float(coordinate)))
    result = dict(minimum_tool_m=list(map(float,box[:3])),maximum_tool_m=list(map(float,box[3:])),coincident_faces=coincident,
                  geometry=_payload_range(slabs,unit="distance_m",box=box))
    for mode,constraints in modes.items():
        result[mode] = _payload_range(constraints|slabs,unit="distance_m",box=box)
    return result


def _range_by_joint(rows,unit):
    result = _payload_range(rows,unit=unit)
    axes = dict.fromkeys(key[0] for key in rows)
    result["per_joint"] = {axis:_payload_range({key:value for key,value in rows.items() if key[0]==axis},unit=unit) for axis in axes}
    return result


def _robust_placement(reference,direction,modes,gradients,tolerance,box,*,unit,gradient_scale,per_joint=True):
    robust = {}
    for mode,constraints in modes.items():
        rows = {}
        for key,(bias,slope,cap,criteria) in constraints.items():
            gradient = gradients[key]
            corner = tuple(t if g>=0 else -t for g,t in zip(gradient,tolerance))
            support = gradient_scale*sum(g*Fraction(t) for g,t in zip(gradient,corner))
            if not support or cap is None:
                rows[key] = (bias,slope,cap,criteria)
            else:
                for side in (-1,1):
                    offset = tuple(side*t for t in corner)
                    adjusted = (bias,slope+side*support) if unit=="payload_kg" else (bias+side*support,slope)
                    rows[(*key,offset,support)] = (*adjusted,cap,criteria)
        robust[mode] = rows
    result = dict(half_widths_tool_m=list(tolerance))
    for mode,rows in robust.items():
        result[mode] = _range_by_joint(rows,unit) if unit=="payload_kg" and per_joint else _payload_range(rows,unit=unit)
    if box is not None:
        minimum = [Fraction(v)+Fraction(t) for v,t in zip(box[:3],tolerance)]
        maximum = [Fraction(v)-Fraction(t) for v,t in zip(box[3:],tolerance)]
        impossible = [axis for axis,lo,hi in zip("xyz",minimum,maximum) if lo>hi]
        if impossible:
            empty = dict(status="infeasible",minimum_distance_m=None,maximum_distance_m=None,
                         reason="placement tolerance exceeds fixture width",axes=impossible)
            fixture = {mode:dict(empty) for mode in ("geometry",*robust)}
            fixture.update(minimum_tool_m=list(map(float,minimum)),maximum_tool_m=list(map(float,maximum)))
        else:
            fixture = _fixture_box_study(minimum+maximum,reference,direction,robust)
        result["fixture_box"] = fixture
    return result


def _through_holes_x(holes,lengths,center):
    if not isinstance(holes,list):
        raise ValueError("through_holes_x must be a list of circular bores")
    bores = []
    for hole in holes:
        if not isinstance(hole,dict) or set(hole)!={"center_yz_m","diameter_m"}:
            raise ValueError("Each x bore requires center_yz_m and diameter_m")
        location,diameter = hole["center_yz_m"],hole["diameter_m"]
        if (not isinstance(location,(list,tuple)) or len(location)!=2 or
                any(type(v) not in (int,float) or not math.isfinite(v) for v in location) or
                type(diameter) not in (int,float) or not math.isfinite(diameter) or diameter<=0):
            raise ValueError("Each x bore needs two finite tool-frame coordinates and a positive finite diameter")
        y,z = (Fraction(str(v)) for v in location)
        radius = Fraction(str(diameter))/2
        if abs(y-center[1])+radius>lengths[1]/2 or abs(z-center[2])+radius>lengths[2]/2:
            raise ValueError("An x bore extends beyond its fixture block")
        if any((y-cy)**2+(z-cz)**2<(radius+r)**2 for cy,cz,r in bores):
            raise ValueError("Fixture x bores overlap")
        bores.append((y,z,radius))
    return bores


def _fixture_washers(spec,bores,dims,origin,stock_mass,stock_com):
    names = ("outer_diameter_m","inner_diameter_m","thickness_m","density_kg_m3")
    if (not isinstance(spec,dict) or set(spec)!={*names,"face"} or spec["face"] not in ("+x","-x")
            or any(type(spec[k]) not in (int,float) or not math.isfinite(spec[k]) or spec[k]<=0 for k in names)):
        raise ValueError("Specify washer diameters, thickness and density as positive finite numbers and face +x or -x")
    if not bores:
        raise ValueError("Fixture washers require at least one through bore")
    outer,inner,thickness,density = (Fraction(str(spec[k])) for k in names)
    if inner>=outer:
        raise ValueError("Washer outer diameter must exceed its inner diameter")
    unit_volume = Fraction(math.pi)*(outer-inner)*(outer+inner)*thickness/4
    unit_mass = density*unit_volume
    washer_mass = len(bores)*unit_mass
    if not float(unit_mass) or not float(unit_volume):
        raise ValueError("Washer volume or mass falls below the numeric range")
    sign = 1 if spec["face"]=="+x" else -1
    x = origin[0]+sign*(dims[0]+thickness)/2
    centers = [(x,y,z) for y,z,_ in bores]
    combined = washer_mass+stock_mass
    com = [float((stock_mass*stock_com[k]+unit_mass*sum(c[k] for c in centers))/combined) for k in range(3)]
    holes = []
    for i,(y,z,bore_radius) in enumerate(bores):
        edges = {f"{axis}_{label}":h/2+direction*(c-o)-outer/2
                 for axis,h,c,o in zip(("y","z"),dims[1:],(y,z),origin[1:])
                 for direction,label in ((1,"min"),(-1,"max"))}
        aperture = inner/2-bore_radius
        holes.append(dict(hole_index=i,center_m=list(map(float,centers[i])),edge_margins_m={k:float(v) for k,v in edges.items()},
                          inner_edge_to_bore_margin_m=float(aperture),passes=min(edges.values())>=0 and aperture>=0))
    pairs = []
    for i,(y,z,_) in enumerate(bores):
        for j,(v,w,_) in enumerate(bores[:i]):
            squared = (y-v)**2+(z-w)**2
            distance = math.hypot(float(y-v),float(z-w))
            margin = (squared-outer**2)/(Fraction.from_float(distance)+outer)
            pairs.append(dict(hole_indices=[j,i],margin_m=float(margin),passes=margin>=0))
    data = dict(**spec,count=len(bores),unit_volume_m3=float(unit_volume),unit_mass_kg=float(unit_mass),
                total_mass_kg=float(washer_mass),holes=holes,pairs=pairs,
                minimum_edge_margin_m=min(min(h["edge_margins_m"].values()) for h in holes),
                minimum_neighbor_margin_m=min((r["margin_m"] for r in pairs),default=None),
                seating_passes=all(r["passes"] for r in holes+pairs))
    return float(combined),com,data


def _fixture_block(spec):
    required = {"dimensions_m","center_m","density_kg_m3"}
    if not isinstance(spec,dict) or not required<=spec.keys() or spec.keys()-required-{"through_holes_x","washers_x"}:
        raise ValueError("fixture_block requires dimensions_m, center_m and density_kg_m3")
    lengths,center,density = spec["dimensions_m"],spec["center_m"],spec["density_kg_m3"]
    for key,vector in (("dimensions_m",lengths),("center_m",center)):
        if not isinstance(vector,(list,tuple)) or len(vector)!=3 or any(type(v) not in (float,int) or not math.isfinite(v) for v in vector):
            raise ValueError(f"fixture_block.{key} requires three finite numbers")
    if any(v<=0 for v in lengths) or type(density) not in (float,int) or not math.isfinite(density) or density<=0:
        raise ValueError("Fixture block dimensions and density must be positive and finite")
    dims = [Fraction(str(v)) for v in lengths]
    origin = [Fraction(str(v)) for v in center]
    gross = volume = math.prod(dims)
    metadata = {}
    bores = []
    if "through_holes_x" in spec:
        bores = _through_holes_x(spec["through_holes_x"],dims,origin)
        removed = [Fraction(math.pi)*r**2*dims[0] for _,_,r in bores]
        volume -= sum(removed)
        if volume<=0:
            raise ValueError("No fixture material remains after subtracting bores")
        # First moments about the stock center reduce cancellation for offset frames.
        cy = origin[1]-sum(v*(b[0]-origin[1]) for v,b in zip(removed,bores))/volume
        cz = origin[2]-sum(v*(b[1]-origin[2]) for v,b in zip(removed,bores))/volume
    try:
        if "through_holes_x" in spec:
            metadata = dict(through_holes_x=spec["through_holes_x"],gross_volume_m3=float(gross),
                            removed_volume_m3=float(sum(removed)),com_m=[center[0],float(cy),float(cz)])
        stock_mass = volume*Fraction(str(density))
        volume_m3,mass_kg = float(volume),float(stock_mass)
        if "washers_x" in spec:
            stock_com = (origin[0],cy,cz) if bores else origin
            metadata.update(stock_mass_kg=mass_kg,stock_com_m=list(map(float,stock_com)))
            mass_kg,metadata["com_m"],metadata["washers_x"] = _fixture_washers(
                spec["washers_x"],bores,dims,origin,stock_mass,stock_com)
    except OverflowError as error:
        raise ValueError("Fixture block volume or mass exceeds the numeric range") from error
    if not volume_m3 or not mass_kg:
        raise ValueError("Fixture block volume or mass falls below the numeric range")
    return dict(dimensions_m=list(lengths),center_m=list(center),density_kg_m3=density,volume_m3=volume_m3,mass_kg=mass_kg,**metadata)


def _offset_profile_distance(point, half_sizes, corner, offset):
    """Signed distance to the rounded profile minus a signed offset."""
    delta = [abs(c)-h+corner for c,h in zip(point,half_sizes)]
    threshold = corner+offset
    if max(delta)<=0:
        value = max(delta)-threshold
        return float(value),(value>0)-(value<0)
    squared = sum(max(0,d)**2 for d in delta)
    scale = max(abs(threshold),*delta)
    norm = math.hypot(*(float(max(0,d)/scale) for d in delta))
    if threshold<0:
        return float(scale*Fraction.from_float(norm)-threshold),1
    # Compare squared decimal inputs before rounding the reported distance.
    difference = squared-threshold**2
    denominator = scale*Fraction.from_float(norm+float(threshold/scale))
    return float(difference/denominator),(difference>0)-(difference<0)


def _flange_hole_margins(center, radius, outer, inner, tolerance, outer_radius, inner_radius):
    far = [c + (t if c >= 0 else -t) for c,t in zip(center,tolerance)]
    near = [max(0,c-t) if c>=0 else min(0,c+t) for c,t in zip(center,tolerance)]
    if outer_radius:
        outside,sign = _offset_profile_distance(far,outer,outer_radius,-radius)
        outer_gap,outer_clear = -outside,sign<=0
    else:
        # Retain the four signed face margins of the square-corner profile.
        outer_gap = min(h-abs(c) for h,c in zip(outer,far))-radius
        outer_clear = outer_gap>=0
    void_gap,sign = _offset_profile_distance(near,inner,inner_radius,radius)
    void_clear = sign>=0
    return dict(outer_margin_m=float(outer_gap),inner_void_margin_m=void_gap,
                outer_witness_center_yz_m=list(map(float,far)),void_witness_center_yz_m=list(map(float,near)),
                passes=outer_clear and void_clear)


def _flange_projection(section, holes, tolerance, oversize,outer_radius=None,inner_radius=None):
    if not holes:
        raise ValueError("Flange projection requires fixture_block with at least one through_holes_x bore")
    if tolerance is None:
        tolerance = [0,0]
    if oversize is None:
        oversize = 0
    if (not isinstance(tolerance,(tuple,list)) or len(tolerance)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in [*tolerance,oversize])):
        raise ValueError("Hole tolerances require finite nonnegative YZ half widths and diameter oversize")
    outer = [Fraction(str(v))/2 for v in (section.outer_height_m,section.outer_width_m)]
    wall = Fraction(str(section.wall_thickness_m))
    inner = [v-wall for v in outer]
    if min(inner)<=0:
        raise ValueError("Flange projection requires a rectangular hollow section")
    radii = [0 if v is None else v for v in (outer_radius,inner_radius)]
    if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in radii):
        raise ValueError("Flange corner radii must be finite nonnegative lengths")
    ro,ri = (Fraction(str(v)) for v in radii)
    if ro>min(outer) or ri>min(inner):
        raise ValueError("Flange corner radius exceeds its profile half size")
    # A rounded rectangle is its inset core plus a disk. Its support in a
    # unit direction n is core_y*|ny| + core_z*|nz| + radius. The minimum
    # outer-minus-inner support occurs on an axis or the 45-degree diagonal.
    difference = ro-ri
    if difference>wall and 2*(difference-wall)**2>=difference**2:
        raise ValueError("Inner opening touches or crosses the rounded outer profile")
    errors = [Fraction(str(v)) for v in tolerance]
    enlargement = Fraction(str(oversize))/2
    records = []
    for index,hole in enumerate(holes):
        center = [Fraction(str(v)) for v in hole["center_yz_m"]]
        radius = Fraction(str(hole["diameter_m"]))/2
        records.append(dict(hole_index=index,**hole,
                            nominal=_flange_hole_margins(center,radius,outer,inner,[0,0],ro,ri),
                            worst_case=_flange_hole_margins(center,radius+enlargement,outer,inner,errors,ro,ri)))
    governing = {}
    for field in ("outer_margin_m","inner_void_margin_m"):
        minimum = min(row["worst_case"][field] for row in records)
        governing[field] = dict(minimum_m=minimum,hole_indices=[row["hole_index"] for row in records if row["worst_case"][field]==minimum])
    return dict(outer_dimensions_yz_m=[section.outer_height_m,section.outer_width_m],wall_thickness_m=section.wall_thickness_m,
                outer_corner_radius_m=float(ro),inner_corner_radius_m=float(ri),
                hole_position_tolerance_yz_m=list(tolerance),hole_diameter_oversize_m=oversize,holes=records,
                nominal_passes=all(row["nominal"]["passes"] for row in records),
                passes=all(row["worst_case"]["passes"] for row in records),governing=governing)


def _rotation_fit_witnesses(p,f,pe,fe,angles):
    """Extrema of ||u - R(theta)f|| over four relative error corners."""
    lo,hi = angles
    for sy in (-1,1):
        for sz in (-1,1):
            signs = [sy,sz]
            plate = [v+s*t for v,s,t in zip(p,signs,pe)]
            flange_error = [-s*t for s,t in zip(signs,fe)]
            u = [a-b for a,b in zip(plate,flange_error)]
            for angle in dict.fromkeys((lo,hi)):
                # Keep an exact zero-angle evaluation for parity with fixed bores.
                # Normalize the half-angle pair algebraically. Rounded trig
                # values must not stretch the bore radius at a tangent angle.
                hc = Fraction.from_float(math.cos(angle/2))
                hs = Fraction.from_float(math.sin(angle/2))
                unit = hc*hc+hs*hs
                c,sn = (hc*hc-hs*hs)/unit,2*hc*hs/unit
                y,z = f
                rotated = [c*y-sn*z,sn*y+c*z]
                yield angle,plate,[a+b for a,b in zip(rotated,flange_error)],None
            if not any(u) or not any(f) or lo==hi:
                continue
            # The farthest rotating point lies on the ray opposite u. Find the
            # first occurrence relative to lo without enumerating revolutions.
            phase = math.atan2(-float(u[1]),-float(u[0]))-math.atan2(float(f[1]),float(f[0]))
            start_phase = math.atan2(math.sin(lo),math.cos(lo))
            advance = (phase-start_phase)%math.tau
            if advance<=hi-lo:
                u_length = math.hypot(*u)
                f_length = math.hypot(*f)
                rotated = [Fraction.from_float(-float(a)/u_length*f_length) for a in u]
                yield min(hi,lo+advance),plate,[a+b for a,b in zip(rotated,flange_error)],(sum(a*a for a in u),sum(a*a for a in f))


def _squared_distance(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))


def _enclosing_center(points):
    """Incremental minimum enclosing circle with exact rational centers."""
    center,radius2 = points[0],0
    for i,a in enumerate(points):
        if _squared_distance(center,a)<=radius2:
            continue
        center,radius2 = a,0
        for j,b in enumerate(points[:i]):
            if _squared_distance(center,b)<=radius2:
                continue
            center = tuple((x+y)/2 for x,y in zip(a,b))
            radius2 = _squared_distance(center,a)
            for c in points[:j]:
                if _squared_distance(center,c)<=radius2:
                    continue
                ux,uy = (b[k]-a[k] for k in (0,1))
                vx,vy = (c[k]-a[k] for k in (0,1))
                det = 2*(ux*vy-uy*vx)
                u2,v2 = ux*ux+uy*uy,vx*vx+vy*vy
                if det:
                    center = (a[0]+(u2*vy-v2*uy)/det,a[1]+(ux*v2-vx*u2)/det)
                else:
                    _,x,y = max((_squared_distance(x,y),x,y) for x,y in ((a,b),(a,c),(b,c)))
                    center = tuple((m+n)/2 for m,n in zip(x,y))
                radius2 = max(_squared_distance(center,x) for x in (a,b,c))
    return center


def _bounded_shift(points,lo,hi):
    center = _enclosing_center(points)
    if all(a<=x<=b for a,x,b in zip(lo,center,hi)):
        return center
    # A constrained minimizer lies on a box edge. Along that edge the
    # farthest squared distance is t² plus the upper envelope of lines.
    # A minimum is an endpoint, a parabola vertex or a pairwise crossing.
    def edge_candidates(axis,fixed):
        other = 1-axis
        values = {lo[other],hi[other]}
        lines = []
        for pt in points:
            h = pt[other]
            if lo[other]<=h<=hi[other]:
                values.add(h)
            lines.append((-2*h,h*h+(fixed-pt[axis])**2))
        for i,(m,b) in enumerate(lines):
            for n,c in lines[:i]:
                if m!=n:
                    t = (c-b)/(m-n)
                    if lo[other]<=t<=hi[other]:
                        values.add(t)
        for t in values:
            yield (fixed,t) if axis==0 else (t,fixed)
    candidates = (point for axis in (0,1) for fixed in {lo[axis],hi[axis]}
                  for point in edge_candidates(axis,fixed))
    return min(candidates,key=lambda p:(max(_squared_distance(p,q) for q in points),p))


def _common_plate_translation(plate_holes,positions,pe,fe,bounds,rp,rf):
    errors = [a+b for a,b in zip(pe,fe)]
    by_hole = []
    for hole,flange in zip(plate_holes,positions):
        delta = [Fraction(str(f))-Fraction(str(p)) for f,p in zip(flange,hole["center_yz_m"])]
        by_hole.append([(delta[0]+sy*errors[0],delta[1]+sz*errors[1]) for sy in (-1,1) for sz in (-1,1)])
    points = list(dict.fromkeys(p for group in by_hole for p in group))
    lo,hi = [[Fraction(str(v)) for v in row] for row in bounds]
    shift = _bounded_shift(points,lo,hi)
    allowance = rp+rf
    rows = []
    for i,group in enumerate(by_hole):
        worst = max(group,key=lambda p:_squared_distance(p,shift))
        squared = _squared_distance(worst,shift)
        separation = math.hypot(*(float(x-y) for x,y in zip(worst,shift)))
        margin = float(allowance)-separation
        if allowance>=0 and separation:
            margin = float((allowance**2-squared)/(allowance+Fraction.from_float(separation)))
        rows.append(dict(hole_index=i,separation_m=separation,offset_margin_m=margin,
                         passes=min(rp,rf)>=0 and squared<=allowance**2))
    passes = all(row["passes"] for row in rows)
    return dict(status="feasible" if passes else "infeasible",passes=passes,
                plate_shift_yz_m=list(map(float,shift)),holes=rows,
                minimum_offset_margin_m=min(row["offset_margin_m"] for row in rows))


def _hardware_diameter_extrema(holes,spec,shank,plate):
    keys = ("plate_max_diameter_m","min_shank_diameter_m")
    if any(type(spec[k]) not in (int,float) or not math.isfinite(spec[k]) or spec[k]<=0 for k in keys):
        raise ValueError("Hardware bore and shank extrema require positive finite diameters")
    maximum,minimum = (Fraction(str(spec[k])) for k in keys)
    if minimum>shank or maximum<plate or any(maximum<Fraction(str(h["diameter_m"])) for h in holes):
        raise ValueError("Hardware diameter extrema conflict with specified shank or plate bores")
    if minimum>maximum:
        raise ValueError("Minimum shank exceeds maximum plate bore")
    return maximum,minimum


def _circular_face_envelope(block,holes,diameter,radial_float,errors,component):
    half = [Fraction(str(v))/2 for v in block["dimensions_m"][1:]]
    origin = [Fraction(str(v)) for v in block["center_m"][1:]]
    centers = [[Fraction(str(v)) for v in hole["center_yz_m"]] for hole in holes]
    edges = []
    for i,center in enumerate(centers):
        for k,axis in enumerate(("y","z")):
            for sign,label in ((-1,"min"),(1,"max")):
                witness = center.copy()
                witness[k] += sign*(errors[k]+radial_float)
                margin = half[k]-sign*(witness[k]-origin[k])-diameter/2
                edges.append(dict(hole_index=i,edge=f"{axis}_{label}",margin_m=float(margin),passes=margin>=0,
                                  **{f"{component}_center_yz_m":list(map(float,witness))}))
    pairs = []
    for i,first in enumerate(centers):
        for j in range(i+1,len(centers)):
            # First close the axis-aligned center boxes, then bring the shanks
            # together along the shortest line between the resulting centers.
            delta = [y-x for x,y in zip(first,centers[j])]
            move = [(1 if d>=0 else -1)*min(abs(d)/2,t) for d,t in zip(delta,errors)]
            a = [x+m for x,m in zip(first,move)]
            b = [x-m for x,m in zip(centers[j],move)]
            gap = [y-x for x,y in zip(a,b)]
            squared = sum(v*v for v in gap)
            distance = math.hypot(*gap)
            threshold = 2*radial_float+diameter
            passes = squared>=threshold**2
            if squared<=(2*radial_float)**2:
                margin = -float(diameter)
                ca = cb = [float((x+y)/2) for x,y in zip(a,b)]
            else:
                margin = float((squared-threshold**2)/(Fraction.from_float(distance)+threshold))
                offset = [float(v)/distance*float(radial_float) for v in gap]
                ca = [float(x)+d for x,d in zip(a,offset)]
                cb = [float(x)-d for x,d in zip(b,offset)]
            pairs.append(dict(hole_indices=[i,j],margin_m=margin,passes=passes,**{f"{component}_centers_yz_m":[ca,cb]}))
    return dict(edges=edges,pairs=pairs,
                minimum_edge_margin_m=min(row["margin_m"] for row in edges),
                minimum_pair_margin_m=min((row["margin_m"] for row in pairs),default=None),
                passes=all(row["passes"] for row in edges+pairs))


def _head_envelope(block,holes,spec,errors,shank,plate):
    fields = {"max_head_diameter_m","plate_max_diameter_m","min_shank_diameter_m"}
    if (not block or not isinstance(spec,dict) or set(spec)!=fields
            or type(spec["max_head_diameter_m"]) not in (int,float)
            or not math.isfinite(spec["max_head_diameter_m"]) or spec["max_head_diameter_m"]<=0):
        raise ValueError("Head envelope requires fixture block and positive head, maximum bore and minimum shank diameters")
    maximum,minimum = _hardware_diameter_extrema(holes,spec,shank,plate)
    radial_float = (maximum-minimum)/2
    head = Fraction(str(spec["max_head_diameter_m"]))
    return dict(inputs=spec,radial_shank_float_m=float(radial_float),
                **_circular_face_envelope(block,holes,head,radial_float,errors,"head"))


def _inward_decimal_window(lower,upper,*,open_upper=False):
    # Forward checks parse printed numbers as decimal inputs.
    l,h = float(lower),float(upper)
    if Fraction(str(l))<lower:
        l = math.nextafter(l,math.inf)
    if Fraction(str(h))>upper or (open_upper and Fraction(str(h))==upper):
        h = math.nextafter(h,-math.inf)
    return [l,h] if l<=h else None


def _blind_bolt(spec,stack_min,stack_max,seat_exists):
    required = {"underhead_length_limits_m","min_engagement_m","min_bottom_clearance_m"}
    dimensions = ("usable_thread_start","usable_thread_end","blind_hole_depth")
    optional = {name+suffix for name in dimensions for suffix in ("_m","_limits_m")}|{"tip_thread_runout_m","rear_wall"}
    if not isinstance(spec,dict) or not required<=spec.keys() or spec.keys()-required-optional:
        raise ValueError("Blind bolt requires length limits, usable thread interval, blind depth and both minimum margins")
    def length(v):
        if type(v) not in (int,float) or not math.isfinite(v) or v<0:
            raise ValueError("Blind bolt dimensions must be finite nonnegative lengths")
        return Fraction(str(v))
    def limits(key,source=spec):
        v = source[key]
        if not isinstance(v,(list,tuple)) or len(v)!=2:
            raise ValueError(f"{key} requires two limits")
        left,right = map(length,v)
        if left>right:
            raise ValueError(f"{key} requires ordered limits")
        return left,right
    def dimension(name):
        scalar,range_key = name+"_m",name+"_limits_m"
        if range_key not in spec:
            if scalar not in spec:
                raise ValueError(f"Supply {scalar} or {range_key}")
            value = length(spec[scalar])
            return value,value
        a,b = limits(range_key)
        if scalar in spec and not a<=length(spec[scalar])<=b:
            raise ValueError(f"{range_key} must include the nominal dimension")
        return a,b
    low,high = limits("underhead_length_limits_m")
    (start_min,start_max),(end_min,end_max),(depth_min,depth_max) = map(dimension,dimensions)
    runout = length(spec.get("tip_thread_runout_m",0))
    min_engagement,min_clearance = [length(spec[k]) for k in ("min_engagement_m","min_bottom_clearance_m")]
    if low<=0 or runout>low or start_max>=end_min or end_max>depth_min:
        raise ValueError("Bolt and tapped-member dimensions must be physically ordered across all supplied limits")
    rear = None
    if "rear_wall" in spec:
        wall = spec["rear_wall"]
        if not isinstance(wall,dict) or set(wall)!={"member_thickness_limits_m","drill_point_extension_limits_m","min_remaining_wall_m"}:
            raise ValueError("Rear wall requires tapped-member thickness limits, drill point extension limits and minimum wall")
        member_min,member_max = limits("member_thickness_limits_m",wall)
        point_min,point_max = limits("drill_point_extension_limits_m",wall)
        needed_wall = length(wall["min_remaining_wall_m"])
        if member_min<=0:
            raise ValueError("Tapped member thickness must be positive")
        remaining = member_min-depth_max-point_max
        wall_margin = remaining-needed_wall
        rear = dict(inputs=wall,minimum_remaining_wall_m=float(remaining),
                    maximum_remaining_wall_m=float(member_max-depth_min-point_min),wall_margin_m=float(wall_margin),
                    passes=remaining>0 and wall_margin>=0)
    if not seat_exists:
        result = dict(inputs=spec,assessed=False,passes=False,feasible_underhead_length_range_m=None,sizing_status="unassessed")
        if rear is not None:
            result["rear_wall"] = rear
        return result
    short,deep = low-stack_max,high-stack_min
    engaged = max(0,min(end_min,short-runout)-start_max)
    most_engaged = max(0,min(end_max,deep-runout)-start_min)
    clearance = depth_min-deep
    lower = stack_max+start_max+min_engagement+runout if min_engagement else runout
    upper = stack_min+depth_min-min_clearance
    window = None
    if end_min-start_max<min_engagement:
        status = "insufficient_usable_thread"
    elif lower>upper or upper<=0:
        status = "no_length_meets_both_limits"
    else:
        window = _inward_decimal_window(lower,upper)
        status = "feasible" if window else "no_representable_length"
    result = dict(inputs=spec,assessed=True,min_tip_reach_m=float(short),max_tip_reach_m=float(deep),
                minimum_engagement_m=float(engaged),maximum_engagement_m=float(most_engaged),
                minimum_bottom_clearance_m=float(clearance),maximum_bottom_clearance_m=float(depth_max-short),
                feasible_underhead_length_range_m=window,sizing_status=status,
                minimum_length_inclusive=lower>0 if window is not None else None,
                engagement_margin_m=float(engaged-min_engagement),bottom_clearance_margin_m=float(clearance-min_clearance),
                engagement_passes=engaged>=min_engagement,bottom_clearance_passes=clearance>=min_clearance,
                passes=engaged>=min_engagement and clearance>=min_clearance)
    if rear is not None:
        required_increase = max(0,min_clearance-clearance)
        increases = _inward_decimal_window(required_increase,wall_margin,open_upper=needed_wall==0)
        rear.update(required_depth_increase_m=float(required_increase),depth_increase_range_m=increases,
                    depth_change_can_meet_bottom_and_wall=increases is not None,
                    deeper_cut_available=increases is not None and increases[1]>0,
                    depth_change_can_meet_bolt_and_wall=increases is not None and result["engagement_passes"])
        result.update(rear_wall=rear,bolt_only_passes=result["passes"],bolt_only_sizing_status=status,
                      bolt_only_feasible_underhead_length_range_m=window)
        if not rear["passes"]:
            result.update(passes=False,sizing_status="insufficient_rear_wall",feasible_underhead_length_range_m=None,
                          minimum_length_inclusive=None)
    return result


def _pocket_axial(block, spec):
    required = {"pocket_depth_limits_m","washer_thickness_limits_m"}
    requirements = {"min_remaining_floor_m","min_washer_projection_m"}
    optional = requirements|{"plate_thickness_limits_m","bolt"}
    if not isinstance(spec,dict) or not required<=spec.keys() or spec.keys()-required-optional:
        raise ValueError("Axial pocket check requires pocket depth and washer thickness limits")
    def numeric(v):
        return type(v) in (float,int) and math.isfinite(v)
    def interval(key):
        v = spec[key]
        if not isinstance(v,(list,tuple)) or len(v)!=2 or not all(numeric(x) for x in v) or not 0<=v[0]<=v[1]:
            raise ValueError("Axial dimension limits must be ordered finite nonnegative lengths")
        return tuple(Fraction(str(x)) for x in v)
    dl,dh = interval("pocket_depth_limits_m")
    tl,th = interval("washer_thickness_limits_m")
    nominal = Fraction(str(block["washers_x"]["thickness_m"]))
    if tl<=0 or not tl<=nominal<=th:
        raise ValueError("Washer thickness limits must be positive and contain nominal thickness")
    for key in requirements&spec.keys():
        if not numeric(spec[key]) or (key=="min_remaining_floor_m" and spec[key]<0):
            raise ValueError("Axial requirements must be finite and minimum floor must be nonnegative")
    plate = Fraction(str(block["dimensions_m"][0]))
    pl,ph = interval("plate_thickness_limits_m") if "plate_thickness_limits_m" in spec else (plate,plate)
    if pl<=0 or not pl<=plate<=ph:
        raise ValueError("Plate thickness limits must be positive and contain the nominal plate thickness")
    floor = pl-dh
    thickest_floor = ph-dl
    projection = tl-dh
    floor_margin = floor-Fraction(str(spec["min_remaining_floor_m"])) if "min_remaining_floor_m" in spec else None
    projection_margin = projection-Fraction(str(spec["min_washer_projection_m"])) if "min_washer_projection_m" in spec else None
    result = dict(inputs=spec,plate_thickness_m=float(plate),plate_thickness_limits_m=[float(pl),float(ph)],
                minimum_remaining_floor_m=float(floor),maximum_remaining_floor_m=float(thickest_floor),
                rear_datum_to_washer_top_min_m=float(floor+tl),rear_datum_to_washer_top_max_m=float(thickest_floor+th),
                minimum_washer_projection_m=float(projection),
                maximum_washer_projection_m=float(th-dl),positive_pocket_depth_at_all_limits=dl>0,
                floor_present_at_all_limits=floor>0,floor_margin_m=float(floor_margin) if floor_margin is not None else None,
                projection_margin_m=float(projection_margin) if projection_margin is not None else None,
                passes=dl>0 and floor>0 and all(v>=0 for v in (floor_margin,projection_margin) if v is not None))
    if "bolt" in spec:
        result["stack_geometry_passes"] = result["passes"]
        result["bolt"] = _blind_bolt(spec["bolt"],floor+tl,thickest_floor+th,dl>0 and floor>0)
        result["passes"] = result["passes"] and result["bolt"]["passes"]
    return result


def _washer_seating_envelope(block,holes,spec,errors,shank,plate,head_spec):
    fields = {"plate_max_diameter_m","min_shank_diameter_m"}
    locator_key = "max_washer_offset_from_bore_m"
    if not block or "washers_x" not in block or not isinstance(spec,dict) or not fields<=spec.keys() or spec.keys()-fields-{locator_key,"pocket"}:
        raise ValueError("Washer seating envelope requires fixture_block.washers_x and bore/shank diameter extrema")
    maximum,minimum = _hardware_diameter_extrema(holes,spec,shank,plate)
    if head_spec is not None and any(head_spec[k]!=spec[k] for k in fields):
        raise ValueError("Head and washer envelopes must use the same bore and shank extrema")
    washer = block["washers_x"]
    inner,outer = [Fraction(str(washer[k])) for k in ("inner_diameter_m","outer_diameter_m")]
    if inner<minimum:
        raise ValueError("Washer opening is smaller than the minimum shank")
    shank_float = (maximum-minimum)/2
    washer_float = (inner-minimum)/2
    total_float = shank_float+washer_float

    def seat(offset,diameter=outer,edge_offset=None,support_id=inner,rating_id=inner):
        faces = _circular_face_envelope(block,holes,diameter,offset if edge_offset is None else edge_offset,errors,"washer")
        # The actual opening and its center displacement share the bore error.
        support = (support_id-maximum)/2-offset
        shank_margin = (rating_id-shank)/2
        faces.update(edge_clearance_passes=all(row["passes"] for row in faces["edges"]),
                     neighbor_clearance_passes=all(row["passes"] for row in faces["pairs"]),
                     minimum_inner_support_margin_m=float(support),full_inner_support_passes=support>=0,
                     maximum_shank_radial_margin_m=float(shank_margin),maximum_shank_fits=shank_margin>=0,
                     passes=faces["passes"] and support>=0 and shank_margin>=0)
        return faces

    result = dict(inputs=spec,radial_shank_float_m=float(shank_float),washer_to_shank_float_m=float(washer_float),
                  total_washer_float_m=float(total_float),**seat(total_float))
    def passage(locator,opening=inner):
        # A pre-installation check uses the independent locator allowance.
        full = (opening-maximum)/2-locator
        minimal = (opening-plate)/2-locator
        return dict(full_plate_bore_containment_margin_m=float(full),contains_largest_plate_bore=full>=0,
                    minimum_plate_bore_containment_margin_m=float(minimal),preserves_plate_flange_passage=minimal>=0 and shank<=plate)

    if locator_key in spec:
        value = spec[locator_key]
        if type(value) not in (int,float) or not math.isfinite(value) or value<0:
            raise ValueError("Washer location requires a finite nonnegative radial offset from the actual bore")
        locator = Fraction(str(value))
        effective = min(locator,total_float)
        result["located_washer"] = dict(max_washer_offset_from_bore_m=value,effective_washer_offset_m=float(effective),
                                        **seat(effective),**passage(locator))
    if "pocket" in spec:
        pocket = spec["pocket"]
        keys = {"pocket_diameter_limits_m","washer_outer_diameter_limits_m","max_pocket_offset_from_bore_m"}
        id_key = "washer_inner_diameter_limits_m"
        if not isinstance(pocket,dict) or not keys<=pocket.keys() or pocket.keys()-keys-{id_key,"axial"}:
            raise ValueError("Pocket requires diameter limits for pocket and washer and a radial pocket offset")
        def limits(key):
            v = pocket[key]
            if (not isinstance(v,(list,tuple)) or len(v)!=2 or
                    any(type(x) not in (float,int) or not math.isfinite(x) or x<=0 for x in v) or v[0]>v[1]):
                raise ValueError("Pocket and washer diameter limits must be ordered positive finite values")
            return tuple(Fraction(str(x)) for x in v)
        pl,ph = limits("pocket_diameter_limits_m")
        wl,wh = limits("washer_outer_diameter_limits_m")
        il,ih = limits(id_key) if id_key in pocket else (inner,inner)
        if not wl<=outer<=wh or not il<=inner<=ih or ih>=wl:
            raise ValueError("Washer limits must contain nominal diameters and keep the largest ID below the smallest OD")
        error = pocket["max_pocket_offset_from_bore_m"]
        if type(error) not in (int,float) or not math.isfinite(error) or error<0:
            raise ValueError("Radial pocket offset must be finite and nonnegative")
        error = Fraction(str(error))
        fit = (pl-wh)/2
        data = dict(minimum_radial_fit_margin_m=float(fit),all_diameters_fit=fit>=0,
                    any_diameters_fit=ph>=wl,passes=False)
        data.update(washer_inner_diameter_limits_m=[float(il),float(ih)],
                    minimum_shank_fits_all_washer_ids=il>=minimum,
                    maximum_shank_fits_all_washer_ids=il>=shank)
        if ph>=wl:
            # Smallest washer governs center offset. Largest insertable washer
            # governs its outer sweep, min(W/2+free_float, Pmax/2+offset).
            locator = error+(ph-wl)/2
            # As ID grows, available float grows, but remaining inner support
            # is constant or increasing. Evaluate support at the least ID that
            # can be installed, outer sweep at maximum ID, and passage at the
            # actual minimum ID before the shank is inserted.
            least_installed_id = max(il,minimum)
            min_free = shank_float+(least_installed_id-minimum)/2
            max_free = shank_float+(ih-minimum)/2
            support_offset = min(locator,min_free)
            effective = min(locator,max_free)
            largest = min(wh,ph)
            edge_offset = min(max_free,error+(ph-largest)/2)
            data.update(**seat(support_offset,largest,edge_offset,least_installed_id,il),**passage(locator,il),
                        support_washer_inner_diameter_m=float(least_installed_id),support_center_offset_m=float(support_offset),
                        passage_washer_inner_diameter_m=float(il),outer_sweep_washer_inner_diameter_m=float(ih),
                        maximum_pocket_limited_offset_m=float(locator),effective_washer_offset_m=float(effective),
                        outer_sweep_washer_diameter_m=float(largest),outer_sweep_center_offset_m=float(edge_offset))
            data["passes"] = data["passes"] and data["all_diameters_fit"]
        if "axial" in pocket:
            data["radial_passes"] = data["passes"]
            data["axial"] = _pocket_axial(block,pocket["axial"])
            data["passes"] = data["radial_passes"] and data["axial"]["passes"]
        result["pocket_washer"] = data
    return result


def _fastener_fit(plate_holes, spec, *, fixture_block=None):
    """Common perpendicular shank axis in two fixed parallel circular bores."""
    keys = {"shank_diameter_m","plate_min_diameter_m","flange_min_diameter_m",
            "plate_position_tolerance_yz_m","flange_position_tolerance_yz_m","flange_centers_yz_m"}
    if not isinstance(spec,dict) or not keys<=spec.keys() or spec.keys()-keys-{"flange_rotation_range_rad","plate_translation_bounds_yz_m","fixed_plate_shift_yz_m","head_envelope","washer_seating_envelope"}:
        raise ValueError("Fastener fit requires shank and minimum bore diameters, both position tolerances and ordered flange centers")
    def numeric(v):
        return type(v) in (int,float) and math.isfinite(v)
    def pair(v):
        return isinstance(v,(list,tuple)) and len(v)==2 and all(numeric(n) for n in v)
    angles = spec.get("flange_rotation_range_rad",[0,0])
    if not pair(angles) or angles[0]>angles[1]:
        raise ValueError("Flange rotation range requires two ordered finite angles in radians")
    bounds = spec.get("plate_translation_bounds_yz_m")
    if "plate_translation_bounds_yz_m" in spec:
        if (not isinstance(bounds,(list,tuple)) or len(bounds)!=2 or not all(pair(v) for v in bounds)
                or any(a>b for a,b in zip(*bounds))):
            raise ValueError("Plate translation bounds require ordered finite YZ minima and maxima")
        if any(angles):
            raise ValueError("Common plate translation requires zero flange rotation")
    correction = spec.get("fixed_plate_shift_yz_m")
    if "fixed_plate_shift_yz_m" in spec:
        if not pair(correction):
            raise ValueError("Fixed plate shift requires two finite tool-frame coordinates")
        if bounds is not None and any(x<a or x>b for x,a,b in zip(correction,*bounds)):
            raise ValueError("Fixed plate shift exceeds the supplied translation bounds")
    ds = [spec[key] for key in ("shank_diameter_m","plate_min_diameter_m","flange_min_diameter_m")]
    if any(not numeric(v) or v<=0 for v in ds):
        raise ValueError("Shank and minimum bore diameters must be positive and finite")
    shank,plate,flange = [Fraction(str(v)) for v in ds]
    positions = spec["flange_centers_yz_m"]
    if (not plate_holes or not isinstance(positions,(list,tuple)) or len(positions)!=len(plate_holes)
            or not all(pair(v) for v in positions)):
        raise ValueError("Supply one finite YZ flange center per fixture block through bore in matching order")
    if any(plate>Fraction(str(h["diameter_m"])) for h in plate_holes):
        raise ValueError("Minimum plate bore diameter exceeds a nominal fixture bore")
    errors = [spec[key] for key in ("plate_position_tolerance_yz_m","flange_position_tolerance_yz_m")]
    if any(not pair(v) or min(v)<0 for v in errors):
        raise ValueError("Each fastener position tolerance requires two nonnegative finite half widths")
    pe,fe = [[Fraction(str(v)) for v in error] for error in errors]
    rp,rf = (plate-shank)/2,(flange-shank)/2
    allowance = rp+rf
    def evaluate(p,f,opposed_norms=None):
        squared = sum((a-b)**2 for a,b in zip(p,f))
        separation = math.hypot(*(float(a-b) for a,b in zip(p,f)))
        passes = min(rp,rf)>=0 and squared<=allowance**2
        if allowance>=0 and squared:
            # Rationalization preserves the sign of very small offset margins.
            denominator = Fraction.from_float(separation)+allowance
            offset_margin = float((allowance**2-squared)/denominator) if denominator else -separation
        else:
            offset_margin = float(allowance)-separation
        if opposed_norms:
            # Maximum is sqrt(A)+sqrt(B). Its comparison with the allowance
            # uses two exact squarings, even when the witness center is rounded.
            a,b = opposed_norms
            remainder = allowance**2-a-b
            exact_difference = remainder**2-4*a*b
            passes = min(rp,rf)>=0 and remainder>=0 and exact_difference>=0
            offset_margin = float(allowance)-separation
            if remainder>=0 and exact_difference==0 and allowance>=0:
                offset_margin = 0.
        center = None
        if passes:
            center = [float((rf*a+rp*b)/allowance) for a,b in zip(p,f)] if allowance else list(map(float,p))
        return dict(plate_center_yz_m=list(map(float,p)),flange_center_yz_m=list(map(float,f)),
                    separation_m=separation,offset_margin_m=offset_margin,
                    radial_headroom_m=min(float(rp),float(rf),offset_margin/2),
                    passes=passes,common_shank_center_yz_m=center)
    def evaluate_pattern(shift):
        records = []
        for index,(hole,location) in enumerate(zip(plate_holes,positions)):
            p = [Fraction(str(v))+t for v,t in zip(hole["center_yz_m"],shift)]
            f = [Fraction(str(v)) for v in location]
            sign = [1 if a>=b else -1 for a,b in zip(p,f)]
            worst = evaluate([a+s*t for a,s,t in zip(p,sign,pe)],[a-s*t for a,s,t in zip(f,sign,fe)])
            if "flange_rotation_range_rad" in spec:
                if angles[0]==angles[1]==0:
                    worst["flange_rotation_rad"] = 0.
                else:
                    witnesses = []
                    for angle,plate_center,flange_center,norms in _rotation_fit_witnesses(p,f,pe,fe,angles):
                        witness = evaluate(plate_center,flange_center,norms)
                        witnesses.append(dict(witness,flange_rotation_rad=angle))
                    worst = min(witnesses,key=lambda row:(row["passes"],row["offset_margin_m"]))
            records.append(dict(hole_index=index,nominal_centers=evaluate(p,f),worst_case=worst))
        minimum = min(row["worst_case"]["radial_headroom_m"] for row in records)
        return dict(holes=records,nominal_centers_pass=all(row["nominal_centers"]["passes"] for row in records),
                    passes=all(row["worst_case"]["passes"] for row in records),minimum_radial_headroom_m=minimum,
                    governing_hole_indices=[row["hole_index"] for row in records if row["worst_case"]["radial_headroom_m"]==minimum])

    result = dict(inputs=spec,plate_shank_radial_allowance_m=float(rp),flange_shank_radial_allowance_m=float(rf),
                  maximum_center_separation_m=float(allowance) if min(rp,rf)>=0 else None,
                  **evaluate_pattern((0,0)))
    if correction is not None:
        shifted = evaluate_pattern([Fraction(str(v)) for v in correction])
        result["fixed_plate_correction"] = dict(plate_shift_yz_m=list(correction),**shifted)
    if "head_envelope" in spec:
        result["head_envelope"] = _head_envelope(fixture_block,plate_holes,spec["head_envelope"],pe,shank,plate)
    if "washer_seating_envelope" in spec:
        result["washer_seating_envelope"] = _washer_seating_envelope(
            fixture_block,plate_holes,spec["washer_seating_envelope"],pe,shank,plate,spec.get("head_envelope"))
    if bounds is not None:
        result["common_plate_translation"] = _common_plate_translation(plate_holes,positions,pe,fe,bounds,rp,rf)
    return result


def _flange_support_over_rotation(a,b,radius,angles):
    """Maximum axis support of a rotated core rectangle plus a circular fillet."""
    lo,hi = angles
    # In each quadrant a|cos|+b|sin| attains its upper envelope at
    # ±atan2(b,a) mod pi. At that point support is r+sqrt(a²+b²).
    start = math.atan2(math.sin(lo),math.cos(lo))
    peak = math.atan2(float(b),float(a))
    if hi>lo:
        for phase in (peak,-peak):
            advance = (phase-start)%math.pi
            if advance<=hi-lo:
                return min(hi,lo+advance),radius,a*a+b*b
    endpoints = []
    for angle in (lo,hi):
        c,s = Fraction.from_float(math.cos(angle/2)),Fraction.from_float(math.sin(angle/2))
        support = radius+(a*abs(c*c-s*s)+2*b*abs(c*s))/(c*c+s*s)
        endpoints.append((support,angle))
    support,angle = max(endpoints)
    return angle,support,Fraction(0)


def _plate_footprint(section,block,spec,outer_radius):
    half = [Fraction(str(v))/2 for v in (section.outer_height_m,section.outer_width_m)]
    r = 0 if outer_radius is None else outer_radius
    if type(r) not in (int,float) or not math.isfinite(r) or r<0 or Fraction(str(r))>min(half):
        raise ValueError("Flange outer radius must be finite and fit the section half sizes")
    radius = Fraction(str(r))
    a,b = (h-radius for h in half)
    angles = spec.get("flange_rotation_range_rad",[0,0])
    supports = [_flange_support_over_rotation(u,v,radius,angles) for u,v in ((a,b),(b,a))]
    def check(shift):
        edges = {}
        for k,axis in enumerate(("y","z")):
            angle,base,squared = supports[k]
            center = Fraction(str(block["center_m"][k+1]))+Fraction(str(shift[k]))
            size = Fraction(str(block["dimensions_m"][k+1]))/2
            for sign,label in ((-1,"min"),(1,"max")):
                available = size+sign*center
                free = available-base
                passes = free>=0 and free**2>=squared
                if squared:
                    root = math.hypot(float(a),float(b))
                    margin = (float((free**2-squared)/(free+Fraction.from_float(root)))
                              if free>=0 and root else float(free)-root)
                else:
                    margin = float(free)
                edges[f"{axis}_{label}"] = dict(margin_m=margin,passes=passes,
                                                 flange_rotation_rad=angle,plate_edge_m=float(sign*available))
        minimum = min(edge["margin_m"] for edge in edges.values())
        return dict(plate_shift_yz_m=list(shift),passes=all(edge["passes"] for edge in edges.values()),
                    minimum_margin_m=minimum,governing_edges=[k for k,v in edges.items() if v["margin_m"]==minimum],edges=edges)
    result = dict(outer_corner_radius_m=float(radius),flange_rotation_range_rad=list(angles),baseline=check([0,0]))
    if "fixed_plate_shift_yz_m" in spec:
        result["fixed_plate_correction"] = check(spec["fixed_plate_shift_yz_m"])
    return result


def _mass_center(items):
    mass = Fraction(0)
    moments = [Fraction(0) for _ in range(3)]
    for item in items:
        w = Fraction(str(item["mass_kg"]))
        mass += w
        for k,c in enumerate(item["com_m"]):
            moments[k] += w*Fraction(str(c))
    return float(mass),[float(v/mass) for v in moments] if mass else None


def _bolt_hardware(items):
    if not isinstance(items,list):
        raise ValueError("Bolt hardware requires a list of named masses and tool-frame centers")
    names = set()
    for bolt in items:
        if not isinstance(bolt,dict) or set(bolt)!={"name","mass_kg","com_m"}:
            raise ValueError("Each bolt requires name, mass_kg and com_m")
        name = bolt["name"]
        if not isinstance(name,str) or not name.strip() or name in names:
            raise ValueError("Bolt names must be nonempty and unique")
        names.add(name)
        weight,center = bolt["mass_kg"],bolt["com_m"]
        if type(weight) not in (int,float) or not math.isfinite(weight) or weight<=0:
            raise ValueError("Each bolt mass must be positive and finite")
        if not isinstance(center,(tuple,list)) or len(center)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in center):
            raise ValueError("Each bolt center requires three finite tool-frame coordinates")
    mass,center = _mass_center(items)
    return dict(items=items,count=len(items),total_mass_kg=mass,com_m=center)


def _cable_routes(routes):
    if not isinstance(routes,list):
        raise ValueError("Cable routes must be a list of named tool-fixed polylines")
    names = set()
    items = []
    for route in routes:
        required = {"name","linear_density_kg_m","points_m"}
        if not isinstance(route,dict) or not required<=route.keys() or route.keys()-required-{"bend_radii_m"}:
            raise ValueError("Each cable route requires name, linear_density_kg_m and points_m")
        name,density,points = route["name"],route["linear_density_kg_m"],route["points_m"]
        if not isinstance(name,str) or not name.strip() or name in names:
            raise ValueError("Cable route names must be nonempty and unique")
        names.add(name)
        if type(density) not in (int,float) or not math.isfinite(density) or density<=0:
            raise ValueError("Cable linear density must be positive and finite")
        if (not isinstance(points,(list,tuple)) or len(points)<2 or
                any(not isinstance(p,(list,tuple)) or len(p)!=3 or
                    any(type(v) not in (int,float) or not math.isfinite(v) for v in p) for p in points)):
            raise ValueError("A cable route needs at least two finite tool-frame XYZ points")
        if "bend_radii_m" in route:
            segments = rounded_segments(points,route["bend_radii_m"],density)
        else:
            segments = []
            for a,b in zip(points,points[1:]):
                length = math.dist(a,b)
                mass = length*density
                if not math.isfinite(mass) or mass<=0:
                    raise ValueError("Each cable segment must have distinct endpoints and finite positive mass")
                midpoint = [float((Fraction(str(x))+Fraction(str(y)))/2) for x,y in zip(a,b)]
                segments.append(dict(length_m=length,mass_kg=mass,com_m=midpoint))
        mass,center = _mass_center(segments)
        items.append(dict(**route,segments=segments,length_m=math.fsum(seg["length_m"] for seg in segments),
                          mass_kg=mass,com_m=center))
    mass,center = _mass_center(items)
    return dict(items=items,count=len(items),total_length_m=math.fsum(r["length_m"] for r in items),
                total_mass_kg=mass,com_m=center)


def _segment_box_distance(a,b,lo,hi):
    """Exact squared distance and earliest minimizing segment parameter."""
    delta = [y-x for x,y in zip(a,b)]
    breaks = {Fraction(0),Fraction(1)}
    for x,d,left,right in zip(a,delta,lo,hi):
        if d:
            for face in (left,right):
                t = (face-x)/d
                if 0<t<1:
                    breaks.add(t)
    ordered = sorted(breaks)
    candidates = set(breaks)
    for left,right in zip(ordered,ordered[1:]):
        midpoint = (left+right)/2
        linear = quadratic = 0
        for x,d,low,high in zip(a,delta,lo,hi):
            position = x+midpoint*d
            if position<low or position>high:
                face = low if position<low else high
                linear += (x-face)*d
                quadratic += d*d
        if quadratic and left < -linear/quadratic < right:
            candidates.add(-linear/quadratic)
    def evaluate(t):
        p = [x+t*d for x,d in zip(a,delta)]
        q = [max(left,min(x,right)) for x,left,right in zip(p,lo,hi)]
        return _squared_distance(p,q),t,p,q
    return min(evaluate(t) for t in candidates)


def _cable_endpoints(route,requirements,translation):
    if not isinstance(requirements,dict) or not requirements or requirements.keys()-{"start","end"}:
        raise ValueError("Select start or end cable connectors")
    raw = [[Fraction(str(v)) for v in p] for p in route["points_m"]]
    trims = {s["waypoint_index"]:Fraction(str(s["trim_m"])) for s in route["segments"] if s.get("kind")=="arc"}
    def number(v):
        return type(v) in (float,int) and math.isfinite(v)
    def vector(v):
        return isinstance(v,(list,tuple)) and len(v)==3 and all(number(n) for n in v)
    records = []
    for label,r in requirements.items():
        required = {"axis_tool","max_angle_rad","min_straight_lead_m"}
        extra = {"connector_point_m","max_displacement_m"}
        if not isinstance(r,dict) or set(r) not in (required,required|extra):
            raise ValueError("Connector requires axis, angle, lead and optionally both anchor and displacement limit")
        axis,limit,lead = (r[k] for k in ("axis_tool","max_angle_rad","min_straight_lead_m"))
        if (not vector(axis) or not any(axis) or not number(limit) or not 0<=limit<=math.pi or not number(lead) or lead<0):
            raise ValueError("Connector requires a nonzero axis, angle in [0,pi] and nonnegative lead")
        order = list(range(len(raw))) if label=="start" else list(reversed(range(len(raw))))
        origin = raw[order[0]]
        tangent = [v-x for v,x in zip(raw[order[1]],origin)]
        # Skip only exactly collinear, forward segments; a reversal ends the lead.
        last = order[-1]
        for a,b in zip(order[1:],order[2:]):
            d = [x-y for x,y in zip(raw[b],raw[a])]
            if (sum(x*y for x,y in zip(tangent,d))<=0 or
                    any(tangent[k]*d[(k+1)%3]!=d[k]*tangent[(k+1)%3] for k in range(3))):
                last = a
                break
        trim = trims.get(last,0)
        reach2 = _squared_distance(origin,raw[last])
        reach = Fraction.from_float(math.dist(origin,raw[last]))
        threshold = Fraction(str(lead))+trim
        lead_margin = (reach2-threshold**2)/(reach+threshold)
        length = float((reach2-trim**2)/(reach+trim))
        lead_ok = lead_margin>=0
        direction = np.array([float(x/max(map(abs,tangent))) for x in tangent])
        direction /= math.hypot(*direction)
        ax = np.array(axis,dtype=float)/max(map(abs,axis))
        ax /= math.hypot(*ax)
        angle = math.atan2(math.hypot(*np.cross(direction,ax)),float(np.dot(direction,ax)))
        base = dict(route=route["name"],endpoint=label,inward_tangent_tool=direction.tolist(),angle_rad=angle,
                    angle_margin_rad=limit-angle,angle_passes=angle<=limit,straight_lead_m=length,
                    lead_margin_m=float(lead_margin),lead_passes=lead_ok)
        def check(bounds):
            result = dict(**base,passes=angle<=limit and lead_ok)
            if "connector_point_m" in r:
                anchor,tol = r["connector_point_m"],r["max_displacement_m"]
                if not vector(anchor) or not number(tol) or tol<0:
                    raise ValueError("Connector position requires finite XYZ and nonnegative displacement")
                d = [x-Fraction(str(y)) for x,y in zip(origin,anchor)]
                low,high = bounds or ([0]*3,[0]*3)
                t = [max((a,b),key=lambda v:abs(x+v)) for x,a,b in zip(d,low,high)]
                dist2 = sum((x+v)**2 for x,v in zip(d,t))
                actual = math.hypot(*(float(x+v) for x,v in zip(d,t)))
                fits = dist2<=Fraction(str(tol))**2
                result.update(displacement_m=actual,displacement_margin_m=tol-actual,displacement_passes=fits,
                              translation_witness_m=list(map(float,t)),passes=result["passes"] and fits)
            return result
        record = check(None)
        if translation is not None:
            record["installation"] = check(translation)
        records.append(record)
    return records


def _cable_clearance(routes,spec):
    if not routes or not isinstance(spec,dict) or set(spec)!={"routes","obstacles"}:
        raise ValueError("Cable clearance requires named routes and tool-frame box obstacles")
    requirements,obstacles = spec["routes"],spec["obstacles"]
    by_name = {r["name"]:r for r in routes["items"]}
    if not isinstance(requirements,dict) or not requirements or requirements.keys()-by_name.keys():
        raise ValueError("Select at least one existing cable route for clearance")
    if not isinstance(obstacles,list):
        raise ValueError("Cable obstacles must be a list")
    boxes = {}
    def number(v):
        return type(v) in (float,int) and math.isfinite(v)
    for box in obstacles:
        if not isinstance(box,dict) or set(box)!={"name","center_m","dimensions_m"}:
            raise ValueError("Each box requires a name, center and dimensions")
        name = box["name"]
        if not isinstance(name,str) or not name.strip() or name in boxes:
            raise ValueError("Obstacle names must be nonempty and unique")
        for key in ("center_m","dimensions_m"):
            v = box[key]
            if not isinstance(v,(list,tuple)) or len(v)!=3 or not all(number(n) for n in v):
                raise ValueError("Box center and dimensions require three finite coordinates")
        if min(box["dimensions_m"])<=0:
            raise ValueError("Box dimensions must be positive")
        center = [Fraction(str(v)) for v in box["center_m"]]
        half = [Fraction(str(v))/2 for v in box["dimensions_m"]]
        boxes[name] = ([c-h for c,h in zip(center,half)],[c+h for c,h in zip(center,half)])
    results = []
    endpoints = []
    for name,limits in requirements.items():
        if not boxes and (not isinstance(limits,dict) or "endpoints" not in limits):
            raise ValueError("Select at least one obstacle or endpoint per route")
        required = {"radius_m","min_clearance_m"}
        if not boxes and not required.intersection(limits):
            required = set()
        if (not isinstance(limits,dict) or not required<=limits.keys() or limits.keys()-required-{"translation_limits_m","endpoints"}
                or not all(number(limits[k]) for k in required) or (required and (limits["radius_m"]<=0 or limits["min_clearance_m"]<0))):
            raise ValueError("Cable clearance requires positive radius and nonnegative clearance")
        if required:
            radius,clearance = (Fraction(str(limits[k])) for k in ("radius_m","min_clearance_m"))
        points = [[Fraction(str(v)) for v in p] for p in by_name[name]["points_m"]]
        translation = None
        if "translation_limits_m" in limits:
            bounds = limits["translation_limits_m"]
            if (not isinstance(bounds,(list,tuple)) or len(bounds)!=2 or
                    not all(isinstance(v,(list,tuple)) and len(v)==3 and all(number(x) for x in v) for v in bounds)
                    or any(a>b for a,b in zip(*bounds))):
                raise ValueError("Cable translation requires ordered finite lower and upper tool-frame XYZ vectors")
            translation = [[Fraction(str(x)) for x in row] for row in bounds]

        if "endpoints" in limits:
            endpoints.extend(_cable_endpoints(by_name[name],limits["endpoints"],translation))

        def measure(lo,hi):
            if any(by_name[name].get("bend_radii_m",[])):
                return rounded_box_clearance(by_name[name],lo,hi,radius,clearance,_segment_box_distance)
            checks = (_segment_box_distance(a,b,lo,hi) for a,b in zip(points,points[1:]))
            index,(squared,t,p,q) = min(enumerate(checks),key=lambda pair:pair[1][0])
            distance = math.hypot(*(float(x-y) for x,y in zip(p,q)))
            def margin(threshold):
                return float((squared-threshold**2)/(Fraction.from_float(distance)+threshold))
            return dict(segment_index=index,segment_fraction=float(t),
                        centerline_point_m=list(map(float,p)),box_point_m=list(map(float,q)),
                        centerline_distance_m=distance,surface_clearance_m=margin(radius),
                        margin_m=margin(radius+clearance),passes=squared>=(radius+clearance)**2)

        for obstacle,(lo,hi) in boxes.items():
            row = dict(route=name,obstacle=obstacle,**measure(lo,hi))
            if translation is not None:
                tlo,thi = translation
                expanded_lo = [v-t for v,t in zip(lo,thi)]
                expanded_hi = [v-t for v,t in zip(hi,tlo)]
                installed = measure(expanded_lo,expanded_hi)
                # A nearest point q in the expanded box is b-t for some
                # physical box point b and allowed common translation t.
                # Select the feasible t closest to zero on each coordinate.
                original = installed["centerline_point_m"]
                p = [Fraction(str(v)) for v in original]
                q = [max(l,min(x,h)) for x,l,h in zip(p,expanded_lo,expanded_hi)]
                shift = [max(max(tlow,l-y),min(0,min(thigh,h-y)))
                         for y,l,h,tlow,thigh in zip(q,lo,hi,tlo,thi)]
                installed.update(route=name,obstacle=obstacle,nominal_centerline_point_m=original,
                                 translation_witness_m=list(map(float,shift)),
                                 centerline_point_m=[float(x+t) for x,t in zip(p,shift)],
                                 box_point_m=[float(y+t) for y,t in zip(q,shift)])
                installed.setdefault("status","clear" if installed["passes"] else "violation")
                row["installation"] = installed
            results.append(row)
    nominal_pass = all(row["passes"] for row in results+endpoints)
    result = dict(inputs=spec,pairs=results,governing_pair=min(results,key=lambda r:r["margin_m"],default=None),passes=nominal_pass)
    if endpoints:
        result["endpoints"] = endpoints
    if any("installation" in row for row in results+endpoints):
        assessed = [row.get("installation",row) for row in results]
        installed_pass = all(row["passes"] for row in assessed) and all(row.get("installation",row)["passes"] for row in endpoints)
        result.update(nominal_passes=nominal_pass,installation_passes=installed_pass,passes=installed_pass,
                      governing_installed_pair=min(assessed,key=lambda r:r["margin_m"],default=None))
    return result


def _external_forces(items):
    if not isinstance(items,list):
        raise ValueError("External point forces must be a list")
    names = set()
    for item in items:
        required = {"name","point_m","force_n"}
        if not isinstance(item,dict) or not required<=item.keys() or item.keys()-required-{"force_frame"}:
            raise ValueError("Each external point force requires name, point_m and force_n")
        if item.get("force_frame","tool") not in ("tool","world"):
            raise ValueError("External force_frame must be tool or world")
        name = item["name"]
        if not isinstance(name,str) or not name.strip() or name in names:
            raise ValueError("External force names must be nonempty and unique")
        names.add(name)
        for key in ("point_m","force_n"):
            vector = item[key]
            if (not isinstance(vector,(list,tuple)) or len(vector)!=3
                    or any(type(v) not in (int,float) or not math.isfinite(v) for v in vector)):
                raise ValueError("External point force requires finite tool-frame XYZ coordinates and force components")
    return items


def _spring_tethers(items):
    if not isinstance(items,list):
        raise ValueError("Spring tethers must be a list")
    names = set()
    for item in items:
        required = {"name","point_m","anchor_world_m","rest_length_m","stiffness_n_m"}
        if not isinstance(item,dict) or not required<=item.keys() or item.keys()-required-{"max_tension_n","max_extension_m"}:
            raise ValueError("Supply tether name, attachment, world anchor, rest length and stiffness")
        name = item["name"]
        if not isinstance(name,str) or not name.strip() or name in names:
            raise ValueError("Spring tether names must be nonempty and unique")
        names.add(name)
        for key in ("point_m","anchor_world_m"):
            v = item[key]
            if not isinstance(v,(list,tuple)) or len(v)!=3 or any(type(x) not in (int,float) or not math.isfinite(x) for x in v):
                raise ValueError("Tether endpoints require finite XYZ")
        for key in ("rest_length_m","stiffness_n_m"):
            v = item[key]
            if type(v) not in (int,float) or not math.isfinite(v) or v<0 or (key=="stiffness_n_m" and v==0):
                raise ValueError("Tether rest length must be nonnegative and stiffness positive")
        for key in ("max_tension_n","max_extension_m"):
            if key in item and (type(item[key]) not in (int,float) or not math.isfinite(item[key]) or item[key]<0):
                raise ValueError("Tether design limits must be finite and nonnegative")
    return items


def _tether_geometry(tool,item):
    point = transform_point(tool,item["point_m"])
    delta = np.asarray(item["anchor_world_m"])-point
    length = math.hypot(*delta)
    stretch = length-item["rest_length_m"]
    extension = max(0.,stretch)
    return point,delta,length,stretch,extension,item["stiffness_n_m"]*extension


def _sample_tether_path(arm,cases,tethers,spec):
    if not tethers or not isinstance(spec,dict) or set(spec)!={"waypoints","intervals_per_segment"}:
        raise ValueError("Spring path requires tethers, ordered named waypoints and intervals per segment")
    path,n = spec["waypoints"],spec["intervals_per_segment"]
    if (not isinstance(path,list) or len(path)<2 or any(not isinstance(p,str) or p not in cases for p in path)
            or type(n) is not int or not 1<=n<=1000 or (len(path)-1)*n>10000):
        raise ValueError("Use known waypoints, 1 to 1000 intervals per segment and up to 10001 samples")
    peaks,holding_peaks = {},{}
    joints = [j.name for j in arm.actuated_joints()]
    for index,(start,end) in enumerate(zip(path,path[1:])):
        a,b = (np.asarray(cases[label]["joint_angles_rad"]) for label in (start,end))
        for i in range(1 if index else 0,n+1):
            t = i/n
            q = a if i==0 else b if i==n else (1-t)*a+t*b
            fk = forward_kinematics(arm,q)
            axes = np.asarray([fk.joint_axes[j] for j in joints])
            origins = np.asarray([fk.joint_origins[j] for j in joints])
            moments = {}
            for item in tethers:
                point,delta,length,_,extension,tension = _tether_geometry(fk.tool,item)
                name = item["name"]
                applied = (delta/length)*tension if length else np.zeros(3)
                moments[name] = -np.einsum("ij,ij->i",axes,np.cross(point-origins,applied))
                if name not in peaks or length>peaks[name]["length_m"]:
                    peaks[name] = dict(segment_index=index,start=start,end=end,fraction=t,joint_angles_rad=q.tolist(),
                                       point_world_m=point.tolist(),length_m=length,tension_n=tension,extension_m=extension)
            for axis,joint in enumerate(joints):
                signed = math.fsum(float(v[axis]) for v in moments.values())
                if joint not in holding_peaks or abs(signed)>holding_peaks[joint]["absolute_holding_nm"]:
                    holding_peaks[joint] = dict(signed_holding_nm=signed,absolute_holding_nm=abs(signed),
                            segment_index=index,start=start,end=end,fraction=t,joint_angles_rad=q.tolist(),
                            contributions_nm={name:float(v[axis]) for name,v in moments.items()})
    verdicts = []
    for item in tethers:
        row = peaks[item["name"]]
        limits = {}
        for field in ("tension_n","extension_m"):
            if "max_"+field in item:
                maximum = item["max_"+field]
                limits[field] = dict(maximum=maximum,margin=maximum-row[field],passes=row[field]<=maximum)
        row["limits"] = limits
        row["passes"] = all(v["passes"] for v in limits.values()) if limits else None
        if limits:
            verdicts.append(row["passes"])
    return dict(inputs=spec,samples_evaluated=1+(len(path)-1)*n,tethers=peaks,peak_holding_by_joint=holding_peaks,all_limits_pass=all(verdicts) if verdicts else None)


def _payload_point_acceleration(fk,names,point,qd,qdd):
    """Rigid serial revolute chain acceleration, resolved in world coordinates."""
    omega,alpha,linear = np.zeros(3),np.zeros(3),np.zeros(3)
    for i,name in enumerate(names):
        axis = fk.joint_axes[name]
        alpha += axis*qdd[i]+np.cross(omega,axis)*qd[i]
        omega += axis*qd[i]
        endpoint = fk.joint_origins[names[i+1]] if i+1<len(names) else point
        span = endpoint-fk.joint_origins[name]
        linear += np.cross(alpha,span)+np.cross(omega,np.cross(omega,span))
    return linear


def _approach_fits(remaining,profile,travel,speed,accel):
    if remaining<0:
        return False
    if profile=="triangular":
        return remaining**2>=4*travel/Fraction(accel)
    if profile=="trapezoidal":
        return remaining>=travel/Fraction(speed)+Fraction(speed)/Fraction(accel)
    return True


def _worst_ramp_conditions(buildup):
    rate = Fraction(buildup["mean_preload_ramp_n_s"])*(1-Fraction(buildup.get("ramp_rate_shortfall_fraction",0)))
    return rate,Fraction(buildup.get("controller_delay_s",0))


def _span_displacement(left,right,beam_mid,span,limit,*,verdict_only=False):
    # In each half, u is distance from its support divided by the full span.
    # Relative to the support chord the deflection is beam_mid*(3u - 4u³).
    # Displacements share the applied load's sign, so the larger settlement
    # side contains a global maximum of the magnitude.
    near,far = (left,right) if abs(left)>=abs(right) else (right,left)
    u = Fraction(0)
    magnitude = abs(near)
    passes = magnitude<=limit
    if beam_mid:
        square = (3+(far-near)/beam_mid)/12
        if square>0:
            # At the stationary point the total displacement equals near + 8*beam_mid*u³.
            extra_sq = 64*beam_mid**2*square**3
            passes = magnitude<=limit and (limit-magnitude)**2>=extra_sq
            if verdict_only:
                return passes
            u = Fraction(_speed_bound(square,lower=False))
            magnitude += Fraction(_speed_bound(extra_sq,lower=True))
    if verdict_only:
        return passes
    fraction = u if near==left else 1-u
    upper = float(magnitude)
    if Fraction(upper)<magnitude:
        upper = math.nextafter(upper,math.inf)
    signed = math.copysign(upper,beam_mid) if beam_mid else 0.
    return dict(position_from_left_m=float(span*fraction),span_fraction=float(fraction),
                signed_displacement_m=signed,absolute_upper_bound_m=upper,passes=passes)


def _size_shaft_supports(force,beam,span,limit,settlements,has_supports,retention=(1,1)):
    def size(fixed_left,fixed_right):
        def settlement_pair(compliance):
            moving = force*compliance/2
            return ((moving if fixed_left is None else fixed_left)/retention[0],
                    (moving if fixed_right is None else fixed_right)/retention[1])
        def span_check(compliance,verdict_only=False):
            return _span_displacement(*settlement_pair(compliance),beam,span,limit,verdict_only=verdict_only)
        if not force:
            return dict(status="any_positive_stiffness",minimum_stiffness_n_m=None,lower_bound_n_m=0.,
                        witness=span_check(Fraction(0)))
        if not span_check(Fraction(0),True):
            return dict(status="infeasible_with_rigid_adjustable_support",minimum_stiffness_n_m=None,witness=span_check(Fraction(0)))
        # Search positive binary64 stiffnesses. Increasing either stiffness reduces settlement everywhere.
        low,high = 1,0x7fefffffffffffff
        def stiffness(bits):
            return struct.unpack(">d",struct.pack(">Q",bits))[0]
        if not span_check(1/Fraction(stiffness(high)),True):
            return dict(status="no_finite_representable_stiffness",minimum_stiffness_n_m=None,witness=span_check(Fraction(0)))
        while low<high:
            middle = (low+high)//2
            if span_check(1/Fraction(stiffness(middle)),True):
                high = middle
            else:
                low = middle+1
        k = stiffness(low)
        return dict(status="feasible",minimum_stiffness_n_m=k,witness=span_check(1/Fraction(k)))
    result = dict(equal=size(None,None))
    if has_supports:
        result.update(adjust_left_fixed_right=size(None,settlements[1]),adjust_right_fixed_left=size(settlements[0],None))
    return result


def _shaft_mass_properties(shaft):
    keys = {"outer_diameter_m","inner_diameter_m","length_m","density_kg_m3"}
    if (not isinstance(shaft,dict) or not keys<=shaft.keys() or shaft.keys()-keys-{"static_torsion","static_bending","inner_diameter_limits_m","outer_diameter_limits_m"} or
            any(type(shaft[k]) not in (int,float) or not math.isfinite(shaft[k]) for k in keys)
            or not 0<=shaft["inner_diameter_m"]<shaft["outer_diameter_m"]
            or shaft["length_m"]<=0 or shaft["density_kg_m3"]<=0):
        raise ValueError("Screw shaft requires positive length, density, and outer diameter exceeding nonnegative inner diameter")
    outer,inner = Fraction(shaft["outer_diameter_m"]),Fraction(shaft["inner_diameter_m"])
    mass = Fraction(math.pi)*(outer**2-inner**2)*Fraction(shaft["length_m"])*Fraction(shaft["density_kg_m3"])/4
    inertia = mass*(outer**2+inner**2)/8
    value = float(inertia)
    if Fraction(value)<inertia:
        value = math.nextafter(value,math.inf)
    result = dict(inputs=shaft,mass_kg=float(mass),axial_inertia_kg_m2=value)
    if "static_torsion" in shaft:
        spec = shaft["static_torsion"]
        fields = {"torque_nm","shear_modulus_pa","max_shear_stress_pa","max_twist_rad"}
        if (not isinstance(spec,dict) or spec.keys()!=fields
                or any(type(v) not in (int,float) or not math.isfinite(v) for v in spec.values())
                or spec["shear_modulus_pa"]<=0 or min(spec["max_shear_stress_pa"],spec["max_twist_rad"])<0):
            raise ValueError("Specify finite shaft torque, positive shear modulus and nonnegative shear and twist limits")
        polar = Fraction(math.pi)*(outer**4-inner**4)/32
        torque = Fraction(spec["torque_nm"])
        stress = abs(torque)*outer/(2*polar)
        twist = torque*Fraction(shaft["length_m"])/(polar*Fraction(spec["shear_modulus_pa"]))
        stress_margin = Fraction(spec["max_shear_stress_pa"])-stress
        twist_margin = Fraction(spec["max_twist_rad"])-abs(twist)
        result["static_torsion"] = dict(inputs=spec,polar_area_moment_m4=float(polar),peak_shear_stress_pa=float(stress),
                signed_twist_rad=float(twist),shear_stress_margin_pa=float(stress_margin),twist_margin_rad=float(twist_margin),
                shear_passes=stress_margin>=0,twist_passes=twist_margin>=0,passes=stress_margin>=0 and twist_margin>=0)
    if "static_bending" in shaft:
        spec = shaft["static_bending"]
        fields = {"center_load_n","young_modulus_pa","max_stress_pa","max_deflection_m"}
        if (not isinstance(spec,dict) or not fields<=spec.keys() or spec.keys()-fields-{"supports","size_support_stiffness","deflection_reserve_m"}
                or type(spec.get("size_support_stiffness",False)) is not bool
                or any(type(spec[k]) not in (int,float) or not math.isfinite(spec[k]) for k in fields)
                or spec["young_modulus_pa"]<=0 or min(spec["max_stress_pa"],spec["max_deflection_m"])<0):
            raise ValueError("Specify a finite center load, positive Young modulus and nonnegative stress and deflection limits")
        reserve = spec.get("deflection_reserve_m",0)
        if type(reserve) not in (float,int) or not math.isfinite(reserve) or not 0<=reserve<=spec["max_deflection_m"]:
            raise ValueError("Deflection reserve must be finite and between zero and the displacement limit")
        deflection_budget = Fraction(spec["max_deflection_m"])-Fraction(reserve)
        second = Fraction(math.pi)*(outer**4-inner**4)/64
        span,force = Fraction(shaft["length_m"]),Fraction(spec["center_load_n"])
        moment = force*span/4
        normal = abs(moment)*outer/(2*second)
        deflection = force*span**3/(48*Fraction(spec["young_modulus_pa"])*second)
        beam_only = deflection
        supports = {}
        settlements = [Fraction(0),Fraction(0)]
        if "supports" in spec:
            bearings = spec["supports"]
            stiffnesses = {"left_stiffness_n_m","right_stiffness_n_m"}
            ratings = {"left_max_reaction_n","right_max_reaction_n"}
            errors = {"left_stiffness_shortfall_fraction","right_stiffness_shortfall_fraction"}
            if (not isinstance(bearings,dict) or not stiffnesses<=bearings.keys() or bearings.keys()-stiffnesses-ratings-errors
                    or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in bearings.values())
                    or any(bearings[k]==0 for k in stiffnesses) or any(bearings[k]>=1 for k in errors & bearings.keys())):
                raise ValueError("Supply positive support stiffnesses, nonnegative reaction limits, and fractional stiffness shortfalls in [0,1)")
            for side_index,side in enumerate(("left","right")):
                settlement = force/(2*Fraction(bearings[f"{side}_stiffness_n_m"]))
                settlements[side_index] = settlement
                deflection += settlement/2
                cap = bearings.get(f"{side}_max_reaction_n")
                margin = Fraction(cap)-abs(force)/2 if cap is not None else None
                supports[side] = dict(signed_reaction_on_shaft_n=float(-force/2),signed_settlement_m=float(settlement),
                        max_reaction_n=cap,reaction_margin_n=None if margin is None else float(margin),
                        passes=None if margin is None else margin>=0)
        combined = "static_torsion" in shaft
        vm_squared = normal**2+3*stress**2 if combined else normal**2
        limit = Fraction(spec["max_stress_pa"])
        stress_ok = vm_squared<=limit**2
        displacement_margin = deflection_budget-abs(deflection)
        equivalent = _speed_bound(vm_squared,lower=True)
        result["static_bending"] = dict(inputs=spec,area_moment_m4=float(second),center_bending_moment_nm=float(moment),
                peak_bending_stress_pa=float(normal),stress_criterion="von_mises" if combined else "bending",
                governing_stress_pa=equivalent,stress_margin_pa=float(limit)-equivalent,stress_passes=stress_ok,
                signed_center_deflection_m=float(deflection),deflection_margin_m=float(displacement_margin),
                deflection_passes=displacement_margin>=0,passes=stress_ok and displacement_margin>=0)
        peak = _span_displacement(*settlements,beam_only,span,deflection_budget)
        row = result["static_bending"]
        if "deflection_reserve_m" in spec:
            row["deflection_budget"] = dict(specified_limit_m=spec["max_deflection_m"],reserve_m=reserve,
                                            effective_limit_m=float(deflection_budget))
        row.update(peak_span_displacement=peak,midpoint_deflection_margin_m=row["deflection_margin_m"],
                   midpoint_deflection_passes=row["deflection_passes"],deflection_passes=peak["passes"],
                   deflection_margin_m=float(deflection_budget-Fraction(peak["absolute_upper_bound_m"])),
                   passes=stress_ok and peak["passes"])
        if spec.get("size_support_stiffness",False):
            row["support_stiffness_sizing"] = _size_shaft_supports(force,beam_only,span,deflection_budget,
                                                                 settlements,bool(supports))
        if supports:
            row = result["static_bending"]
            row.update(supports=supports,signed_beam_deflection_m=float(beam_only),
                       signed_center_settlement_m=float(deflection-beam_only))
            row["passes"] = row["passes"] and all(v["passes"] is not False for v in supports.values())
            if errors & bearings.keys():
                minimum = {}
                for side in ("left","right"):
                    shortfall = Fraction(bearings.get(f"{side}_stiffness_shortfall_fraction",0))
                    minimum[side] = Fraction(bearings[f"{side}_stiffness_n_m"])*(1-shortfall)
                if spec.get("size_support_stiffness",False):
                    sides = ("left","right")
                    retention = [minimum[k]/Fraction(bearings[f"{k}_stiffness_n_m"]) for k in sides]
                    designs = _size_shaft_supports(force,beam_only,span,deflection_budget,
                                                   settlements,True,retention)
                    adjustable = {"equal":sides,"adjust_left_fixed_right":("left",),"adjust_right_fixed_left":("right",)}
                    for name,design in designs.items():
                        k = design.pop("minimum_stiffness_n_m")
                        design["minimum_nominal_stiffness_n_m"] = k
                        design["effective_stiffness_n_m"] = None if k is None else {
                            side:float(Fraction(k)*retention[i] if side in adjustable[name] else minimum[side])
                            for i,side in enumerate(sides)}
                    row["nominal_support_stiffness_sizing"] = designs
                worst = _span_displacement(force/(2*minimum["left"]),force/(2*minimum["right"]),
                                           beam_only,span,deflection_budget)
                row["support_stiffness_tolerance"] = dict(minimum_stiffness_n_m={k:float(v) for k,v in minimum.items()},
                        peak_span_displacement=worst,deflection_margin_m=float(deflection_budget-Fraction(worst["absolute_upper_bound_m"])),
                        passes=worst["passes"])
                row["passes"] = row["passes"] and worst["passes"]
    dimensions = {}
    for axis in ("inner","outer"):
        nominal = shaft[f"{axis}_diameter_m"]
        key = f"{axis}_diameter_limits_m"
        dimensions[axis] = {"nominal":nominal}
        if key in shaft:
            limits = shaft[key]
            if (not isinstance(limits,(tuple,list)) or len(limits)!=2 or
                    any(type(v) not in (int,float) or not math.isfinite(v) for v in limits)
                    or not 0<=limits[0]<=nominal<=limits[1]):
                raise ValueError(f"{axis} diameter limits must contain the nominal diameter and be nonnegative")
            dimensions[axis] = dict(zip(("minimum","maximum"),limits))
    if min(dimensions["outer"].values())<=max(dimensions["inner"].values()):
        raise ValueError("Minimum outside diameter must exceed maximum bore")
    outside = "outer_diameter_limits_m" in shaft
    if outside or "inner_diameter_limits_m" in shaft:
        base = {k:v for k,v in shaft.items() if k not in ("inner_diameter_limits_m","outer_diameter_limits_m")}
        cases = {}
        for o,od in dimensions["outer"].items():
            for b,id_m in dimensions["inner"].items():
                case = _shaft_mass_properties(dict(base,outer_diameter_m=od,inner_diameter_m=id_m))
                checks = [case[k]["passes"] for k in ("static_bending","static_torsion") if k in case]
                case["structural_passes"] = all(checks) if checks else None
                cases[f"outer_{o}__inner_{b}" if outside else b] = case
        passed = all(c["structural_passes"] for c in cases.values()) if checks else None
        if outside:
            metrics = {"axial_inertia_kg_m2":("axial_inertia_kg_m2",)}
            for group,fields in (("static_bending",("governing_stress_pa","signed_center_deflection_m")),
                                 ("static_torsion",("peak_shear_stress_pa","signed_twist_rad"))):
                if group in shaft:
                    metrics.update({field:(group,field) for field in fields})
            governing = {}
            for metric,path in metrics.items():
                values = {k:abs(v[path[0]] if len(path)==1 else v[path[0]][path[1]]) for k,v in cases.items()}
                peak = max(values.values())
                governing[metric] = [k for k,v in values.items() if v==peak]
            if "static_bending" in shaft:
                spans = {k:v["static_bending"]["peak_span_displacement"]["absolute_upper_bound_m"] for k,v in cases.items()}
                governing["peak_span_displacement_m"] = [k for k,v in spans.items() if v==max(spans.values())]
                if "support_stiffness_tolerance" in result["static_bending"]:
                    values = {k:v["static_bending"]["support_stiffness_tolerance"]["peak_span_displacement"]["absolute_upper_bound_m"]
                              for k,v in cases.items()}
                    governing["support_tolerance_peak_span_displacement_m"] = [k for k,v in values.items() if v==max(values.values())]
            result["diameter_tolerance"] = dict(corners=cases,governing_corners=governing,structural_passes=passed)
        else:
            result["bore_tolerance"] = dict(endpoints=cases,structural_passes=passed)
    return result


def _screw_free_approach(drive,preload=None):
    spec = drive["free_approach"]
    keys = {"gap_reduction_m","time_budget_s","motor_max_speed_rad_s","motor_max_acceleration_rad_s2"}
    if (not isinstance(spec,dict) or not keys<=spec.keys() or spec.keys()-keys-{"force_buildup","motor_dynamics"}
            or any(type(spec[k]) not in (int,float) or not math.isfinite(spec[k]) or spec[k]<0 for k in keys)):
        raise ValueError("Free approach requires nonnegative finite gap reduction, time budget, motor speed and acceleration bounds")
    gap = Fraction(spec["gap_reduction_m"])
    turns = gap/(2*Fraction(drive["lead_per_jaw_m_per_rev"]))
    travel = turns*Fraction(math.tau)*Fraction(drive["motor_to_screw_ratio"])
    speed,accel = spec["motor_max_speed_rad_s"],spec["motor_max_acceleration_rad_s2"]
    dynamics = None
    if "motor_dynamics" in spec:
        inputs = spec["motor_dynamics"]
        fields = {"drag_torque_nm","available_dynamic_torque_nm"}
        if (not isinstance(inputs,dict) or not fields<=inputs.keys() or
                inputs.keys()-fields not in ({"equivalent_inertia_kg_m2"},{"inertia_components"}) or
                any(type(inputs[k]) not in (int,float) or not math.isfinite(inputs[k]) or inputs[k]<0 for k in fields)):
            raise ValueError("Supply motor drag, available dynamic torque and exactly one motor-side inertia specification")
        breakdown = shaft = None
        if "inertia_components" in inputs:
            parts = inputs["inertia_components"]
            if isinstance(parts,dict) and "screw_shaft" in parts:
                if "screw_inertia_kg_m2" in parts:
                    raise ValueError("Choose one screw inertia source")
                shaft = _shaft_mass_properties(parts["screw_shaft"])
                parts = {k:v for k,v in parts.items() if k!="screw_shaft"}
                parts["screw_inertia_kg_m2"] = shaft["axial_inertia_kg_m2"]
            if (not isinstance(parts,dict) or parts.keys()!={"motor_rotor_inertia_kg_m2","screw_inertia_kg_m2","moving_mass_per_jaw_kg"} or
                    any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in parts.values())):
                raise ValueError("Supply nonnegative finite rotor inertia, screw inertia and mass per moving jaw")
            ratio = Fraction(drive["motor_to_screw_ratio"])
            stroke = Fraction(drive["lead_per_jaw_m_per_rev"])/(Fraction(math.tau)*ratio)
            contributions = dict(motor_rotor=Fraction(parts["motor_rotor_inertia_kg_m2"]),
                                 reflected_screw=Fraction(parts["screw_inertia_kg_m2"])/ratio**2,
                                 reflected_jaw_pair=2*Fraction(parts["moving_mass_per_jaw_kg"])*stroke**2)
            exact_inertia = sum(contributions.values())
            resolved = float(exact_inertia)
            if Fraction(resolved)<exact_inertia:
                resolved = math.nextafter(resolved,math.inf)
            if shaft is not None:
                cases = shaft.get("diameter_tolerance",{}).get("corners",shaft.get("bore_tolerance",{}).get("endpoints",{}))
                for case in cases.values():
                    total = contributions["motor_rotor"]+contributions["reflected_jaw_pair"]+Fraction(case["axial_inertia_kg_m2"])/ratio**2
                    upper = float(total)
                    case["equivalent_inertia_kg_m2"] = math.nextafter(upper,math.inf) if Fraction(upper)<total else upper
            breakdown = {k:float(v) for k,v in contributions.items()}
        else:
            resolved = inputs["equivalent_inertia_kg_m2"]
            if type(resolved) not in (int,float) or not math.isfinite(resolved) or resolved<0:
                raise ValueError("Equivalent motor-side inertia must be finite and nonnegative")
        inertia = Fraction(resolved)
        drag = Fraction(inputs["drag_torque_nm"])
        available = Fraction(inputs["available_dynamic_torque_nm"])
        required = drag+inertia*Fraction(accel)
        cap = Fraction(accel)
        if available<drag:
            cap = Fraction(0)
        elif inertia:
            cap = min(cap,(available-drag)/inertia)
        effective = float(cap)
        if Fraction(effective)>cap:
            effective = math.nextafter(effective,0.)
        dynamics = dict(inputs=inputs,requested_acceleration_rad_s2=accel,effective_acceleration_rad_s2=effective,
                        required_torque_at_requested_acceleration_nm=float(required),requested_acceleration_passes=available>=required)
        dynamics["equivalent_inertia_kg_m2"] = resolved
        if shaft is not None:
            dynamics["screw_shaft"] = shaft
        if breakdown is not None:
            dynamics["inertia_breakdown_kg_m2"] = breakdown
        accel = effective
    plan = _rest_to_rest(travel,dict(feasible=True,minimum_rad_s=-speed,maximum_rad_s=speed),(-accel,accel))
    plan.update(travel_rad=float(travel),gap_reduction_m=float(gap),screw_revolutions=float(turns),
                time_budget_s=spec["time_budget_s"],time_margin_s=None,passes=False)
    if dynamics is not None:
        plan["motor_dynamics"] = dynamics
    if plan["feasible"]:
        minimum = 0.
        if plan["profile"]=="triangular":
            minimum = _speed_bound(4*travel/Fraction(accel),lower=True)
        elif plan["profile"]=="trapezoidal":
            exact = travel/Fraction(speed)+Fraction(speed)/Fraction(accel)
            minimum = float(exact)
            if Fraction(minimum)<exact:
                minimum = math.nextafter(minimum,math.inf)
        plan.update(minimum_time_s=minimum,time_margin_s=spec["time_budget_s"]-minimum,
                    passes=spec["time_budget_s"]>=minimum)
    if "force_buildup" in spec:
        buildup = spec["force_buildup"]
        keys = {"mean_preload_ramp_n_s","settling_allowance_s","ready_deadline_s"}
        if (preload is None or not isinstance(buildup,dict) or not keys<=buildup.keys()
                or buildup.keys()-keys-{"controller_delay_s","ramp_rate_shortfall_fraction"}
                or any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in buildup.values())):
            raise ValueError("Force buildup requires a specified preload and nonnegative finite ramp rate, settling time and ready deadline")
        if buildup.get("ramp_rate_shortfall_fraction",0)>1:
            raise ValueError("Ramp rate shortfall fraction must lie in [0,1]")
        def check(rate,delay):
            ramp = Fraction(preload)/Fraction(rate) if rate else (None if preload else Fraction(0))
            deadline = buildup["ready_deadline_s"]
            ready = dict(target_mean_preload_per_jaw_n=preload,ramp_time_s=float(ramp) if ramp is not None else None,
                         settling_allowance_s=buildup["settling_allowance_s"],ready_deadline_s=deadline,
                         minimum_ready_time_s=None,time_margin_s=None,passes=False)
            if not plan["feasible"] or ramp is None:
                ready["status"] = "approach_infeasible" if not plan["feasible"] else "preload_ramp_unavailable"
            else:
                tail = ramp+Fraction(buildup["settling_allowance_s"])+delay
                # Compare the triangular motion's squared duration exactly before rounding the total.
                def enough(total):
                    return _approach_fits(Fraction(total)-tail,plan["profile"],travel,speed,accel)
                time = float(Fraction(minimum)+tail)
                while not enough(time):
                    time = math.nextafter(time,math.inf)
                while enough(math.nextafter(time,-math.inf)):
                    time = math.nextafter(time,-math.inf)
                ready.update(minimum_ready_time_s=time,time_margin_s=deadline-time,passes=deadline>=time,
                             status="within_deadline" if deadline>=time else "deadline_exceeded")
            return ready
        rate = Fraction(buildup["mean_preload_ramp_n_s"])
        ready = check(rate,0)
        if {"controller_delay_s","ramp_rate_shortfall_fraction"} & buildup.keys():
            worst_rate,delay = _worst_ramp_conditions(buildup)
            ready["worst_case"] = dict(**check(worst_rate,delay),controller_delay_s=float(delay),
                                       effective_mean_preload_ramp_n_s=float(worst_rate))
        plan["force_buildup"] = ready
    return plan


def _parallel_jaw_inputs(spec):
    fields = {"jaw_normal_tool","friction_coefficient"}
    if not isinstance(spec,dict) or not fields<=spec.keys() or spec.keys()-fields-{"preload_per_jaw_n","contact_spacing_m","contact_midpoint_tool_m","soft_finger_pad_radius_m","max_mean_pad_pressure_pa","preload_tolerance_n","preload_step_n","max_jaw_force_n","opposed_screw_drive"}:
        raise ValueError("Specify a jaw normal, friction coefficient and optional mean preload per jaw")
    normal,mu = spec["jaw_normal_tool"],spec["friction_coefficient"]
    if (not isinstance(normal,(tuple,list)) or len(normal)!=3
            or any(type(x) not in (int,float) or not math.isfinite(x) for x in normal) or not any(normal)):
        raise ValueError("Supply a finite nonzero jaw closing direction in tool coordinates")
    if type(mu) not in (int,float) or not math.isfinite(mu) or mu<=0:
        raise ValueError("Jaw friction coefficient must be finite and positive")
    preload = spec.get("preload_per_jaw_n")
    if "preload_per_jaw_n" in spec and (type(preload) not in (int,float) or not math.isfinite(preload) or preload<0):
        raise ValueError("Jaw preload must be finite and nonnegative")
    unit = np.array(normal,dtype=float)/max(map(abs,normal))
    spacing = spec.get("contact_spacing_m")
    midpoint = spec.get("contact_midpoint_tool_m")
    if "contact_spacing_m" in spec or "contact_midpoint_tool_m" in spec:
        if (type(spacing) not in (int,float) or not math.isfinite(spacing) or spacing<=0
                or not isinstance(midpoint,(list,tuple)) or len(midpoint)!=3
                or any(type(x) not in (int,float) or not math.isfinite(x) for x in midpoint)):
            raise ValueError("Supply positive contact spacing and three finite tool-frame midpoint coordinates")
    radius = spec.get("soft_finger_pad_radius_m")
    if "soft_finger_pad_radius_m" in spec and (type(radius) not in (float,int) or not math.isfinite(radius)
            or radius<=0 or spacing is None or preload is None):
        raise ValueError("Soft-finger pads require a positive radius, contact geometry and a specified preload")
    pressure = spec.get("max_mean_pad_pressure_pa")
    if "max_mean_pad_pressure_pa" in spec and (type(pressure) not in (float,int) or not math.isfinite(pressure)
            or pressure<=0 or radius is None):
        raise ValueError("A mean pressure ceiling requires a positive finite pressure and a finite-pad assessment")
    if "preload_tolerance_n" in spec:
        value = spec["preload_tolerance_n"]
        if pressure is None or type(value) not in (int,float) or not math.isfinite(value) or value<0:
            raise ValueError("Preload tolerance requires a finite-pad pressure ceiling and a nonnegative finite error")
    if "preload_step_n" in spec:
        step = spec["preload_step_n"]
        if pressure is None or type(step) not in (int,float) or not math.isfinite(step) or step<=0:
            raise ValueError("A preload command step requires a finite-pad pressure ceiling and a positive finite step")
    max_force = spec.get("max_jaw_force_n")
    if "max_jaw_force_n" in spec and (pressure is None or type(max_force) not in (float,int)
            or not math.isfinite(max_force) or max_force<0):
        raise ValueError("A per-jaw force ceiling requires a finite-pad pressure analysis and a finite nonnegative force")
    screw = None
    if "opposed_screw_drive" in spec:
        drive = spec["opposed_screw_drive"]
        keys = {"lead_per_jaw_m_per_rev","motor_to_screw_ratio","closing_efficiency","motor_torque_limit_nm"}
        if (pressure is None or not isinstance(drive,dict) or not keys<=drive.keys() or drive.keys()-keys-{"free_approach"}
                or any(type(drive[k]) not in (float,int) or not math.isfinite(drive[k]) for k in keys)
                or drive["lead_per_jaw_m_per_rev"]<=0 or drive["motor_to_screw_ratio"]<=0
                or not 0<drive["closing_efficiency"]<=1 or drive["motor_torque_limit_nm"]<0):
            raise ValueError("Opposed screw sizing requires finite-pad pressure analysis, positive per-jaw lead and ratio, efficiency in (0,1] and nonnegative motor torque limit")
        # One screw revolution advances each jaw by one lead. Opposing spatial forces both do closing work.
        factor = Fraction(drive["lead_per_jaw_m_per_rev"])/(Fraction(math.tau)*Fraction(drive["motor_to_screw_ratio"])*Fraction(drive["closing_efficiency"]))
        rating = Fraction(drive["motor_torque_limit_nm"])
        upper = rating/(2*factor)
        demand = 2*Fraction(preload)*factor
        upper_float = float(upper)
        if Fraction(upper_float)>upper:
            upper_float = math.nextafter(upper_float,-math.inf)
        screw = (upper,dict(inputs=drive,sum_normal_reactions_n=2*preload,
                    required_motor_closing_torque_nm=float(demand),motor_torque_headroom_nm=float(rating-demand),
                    maximum_mean_preload_per_jaw_n=upper_float,passes=demand<=rating))
        if "free_approach" in drive:
            screw[1]["free_approach"] = _screw_free_approach(drive,preload)
    return unit/np.linalg.norm(unit),mu,preload,spacing,midpoint,radius,pressure,max_force,screw


def _preload_command_range(lower,upper,tolerance,command):
    out = dict(tolerance_n=tolerance,minimum_command_per_jaw_n=None,maximum_command_per_jaw_n=None,
               midpoint_command_n=None,maximum_symmetric_error_n=None,specified_command_error_capacity_n=None,
               specified_command_passes=None,status="unassessed")
    if lower is None:
        return out
    def inward(value,up):
        rounded = float(value)
        if up and Fraction(rounded)<value:
            return math.nextafter(rounded,math.inf)
        if not up and Fraction(rounded)>value:
            return math.nextafter(rounded,-math.inf)
        return rounded
    lo,hi,error = Fraction(lower),Fraction(upper),Fraction(tolerance)
    out["specified_command_passes"] = False
    if lo>hi:
        out["status"] = "infeasible_preload"
        return out
    midpoint = float((lo+hi)/2)
    mid = Fraction(midpoint)
    out.update(midpoint_command_n=midpoint,maximum_symmetric_error_n=inward(min(mid-lo,hi-mid),False))
    cmd = Fraction(command)
    if lo<=cmd<=hi:
        out["specified_command_error_capacity_n"] = inward(min(cmd-lo,hi-cmd),False)
    if lo+error>hi-error:
        out["status"] = "infeasible_tracking"
        return out
    low,high = inward(lo+error,True),inward(hi-error,False)
    if low>high:
        out["status"] = "infeasible_tracking"
        return out
    out.update(minimum_command_per_jaw_n=low,maximum_command_per_jaw_n=high,
               specified_command_passes=low<=command<=high,status="feasible")
    return out


def _grid_setting(index,step):
    decimal_step = Decimal(str(step))
    with localcontext() as context:
        context.prec = len(str(index))+len(decimal_step.as_tuple().digits)
        return str(index*decimal_step)


def _preload_command_grid(tracking,step,command):
    spacing = Fraction(str(step))
    requested = Fraction(str(command))/spacing
    on_grid = requested.denominator==1
    out = dict(step_n=step,status=tracking["status"],minimum_index=None,maximum_index=None,
               recommended_index=None,recommended_command_n=None,recommended_command_decimal_n=None,
               residual_margin_n=None,specified_command_on_grid=on_grid,
               specified_command_passes=None if tracking["status"]=="unassessed" else False)
    if tracking["status"]!="feasible":
        return out
    # These are already inward-rounded safe floating commands. Their serialized decimal
    # endpoints define the controller's discrete command range, including exact equality.
    low = Fraction(str(tracking["minimum_command_per_jaw_n"]))
    high = Fraction(str(tracking["maximum_command_per_jaw_n"]))
    first,last = math.ceil(low/spacing),math.floor(high/spacing)
    if first>last:
        out["status"] = "no_grid_command"
        return out
    target = (low+high)/(2*spacing)
    base = math.floor(target)
    index = min(last,max(first,base+int(target-base>Fraction(1,2))))
    exact = index*spacing
    out.update(minimum_index=first,maximum_index=last,recommended_index=index,
               recommended_command_n=float(exact),recommended_command_decimal_n=_grid_setting(index,step),
               residual_margin_n=float(min(exact-low,high-exact)),specified_command_passes=on_grid and first<=requested<=last)
    return out


def _ready_command_selection(grid,drive,approach):
    nominal = _timed_grid_selection(grid,drive,approach,False)
    if "worst_case" not in approach["force_buildup"]:
        return nominal
    worst = _timed_grid_selection(grid,drive,approach,True)
    worst["nominal_selection"] = nominal
    return worst


def _approach_inertia_capacity(requirement,dynamics):
    result = dict(status=requirement["status"],maximum_equivalent_inertia_kg_m2=None,
                  headroom_kg_m2=None,specified_inertia_passes=False)
    if requirement["status"]!="feasible":
        return result
    acceleration = requirement["required_acceleration_rad_s2"]
    if not acceleration:
        return dict(result,status="unbounded",specified_inertia_passes=True)
    net = Fraction(dynamics["available_dynamic_torque_nm"])-Fraction(dynamics["drag_torque_nm"])
    if net<0:
        return dict(result,status="drag_exceeds_rating")
    exact = net/Fraction(acceleration)
    largest_float = float.fromhex("0x1.fffffffffffffp+1023")
    limit = float(min(exact,Fraction(largest_float)))
    if Fraction(limit)>exact:
        limit = math.nextafter(limit,0.)
    specified = dynamics["equivalent_inertia_kg_m2"]
    return dict(result,status="feasible",maximum_equivalent_inertia_kg_m2=limit,
                headroom_kg_m2=limit-specified,specified_inertia_passes=specified<=limit)


def _timed_grid_selection(grid,drive,approach,worst_case):
    out = dict(status=grid["status"],approach_budget_passes=approach["passes"],minimum_index=None,
               maximum_index=None,recommended_index=None,recommended_command_n=None,recommended_command_decimal_n=None,
               minimum_ready_time_s=None,specified_command_passes=None if grid["status"]=="unassessed" else False)
    out["additional_controller_delay"] = dict(chosen=None,weakest=None)
    out["minimum_nominal_ramp_rate"] = dict(mechanically_preferred=None,weakest_mechanical=None)
    if grid["status"]!="feasible":
        return out
    step = Fraction(str(grid["step_n"]))
    spec = drive["free_approach"]
    buildup = spec["force_buildup"]
    available = Fraction(buildup["ready_deadline_s"])-Fraction(buildup["settling_allowance_s"])
    rate,delay = _worst_ramp_conditions(buildup) if worst_case else (Fraction(buildup["mean_preload_ramp_n_s"]),0)
    available -= delay
    travel = Fraction(spec["gap_reduction_m"])*Fraction(math.tau)*Fraction(drive["motor_to_screw_ratio"])/(2*Fraction(drive["lead_per_jaw_m_per_rev"]))
    accel = Fraction(approach.get("motor_dynamics",{}).get("effective_acceleration_rad_s2",spec["motor_max_acceleration_rad_s2"]))
    speed = Fraction(spec["motor_max_speed_rad_s"])
    if "motor_dynamics" in spec:
        dynamics = dict(spec["motor_dynamics"],equivalent_inertia_kg_m2=approach["motor_dynamics"]["equivalent_inertia_kg_m2"])
        def torque_requirement(index):
            command = index*step
            item = dict(index=index,command_n=float(command),minimum_dynamic_motor_torque_nm=None,
                        status="ramp_unavailable",current_rating_passes=False)
            if not rate and command:
                return item
            remaining = available-(command/rate if command else 0)
            budget = Fraction(spec["time_budget_s"])
            duration = min(budget,remaining)
            item["governing_budgets"] = [k for k,v in (("approach",budget),("ready",remaining)) if v==duration]
            if duration<0 or (travel and not duration):
                return dict(item,status="insufficient_time")
            if travel and speed*duration<=travel:
                return dict(item,status="speed_limit")
            required_accel = Fraction(0)
            if travel:
                if 2*travel<=speed*duration:
                    required_accel = 4*travel/duration**2
                else:
                    required_accel = speed**2/(speed*duration-travel)
            if required_accel>Fraction(spec["motor_max_acceleration_rad_s2"]):
                return dict(item,status="acceleration_limit")
            acceleration = float(required_accel)
            if Fraction(acceleration)<required_accel:
                acceleration = math.nextafter(acceleration,math.inf)
            torque = (Fraction(dynamics["drag_torque_nm"])+Fraction(dynamics["equivalent_inertia_kg_m2"])*Fraction(acceleration)
                      if travel else Fraction(0))
            minimum = float(torque)
            if Fraction(minimum)<torque:
                minimum = math.nextafter(minimum,math.inf)
            return dict(item,status="feasible",minimum_dynamic_motor_torque_nm=minimum,
                        required_acceleration_rad_s2=acceleration,current_rating_passes=dynamics["available_dynamic_torque_nm"]>=minimum)
        target,weak = grid["recommended_index"],grid["minimum_index"]
        requirements = {}
        for index in dict.fromkeys((target,weak)):
            row = torque_requirement(index)
            row["inertia_capacity"] = _approach_inertia_capacity(row,dynamics)
            shaft = approach["motor_dynamics"].get("screw_shaft",{})
            cases = shaft.get("diameter_tolerance",{}).get("corners",shaft.get("bore_tolerance",{}).get("endpoints",{}))
            if cases:
                capacities = {}
                for name,case in cases.items():
                    model = dict(dynamics,equivalent_inertia_kg_m2=case["equivalent_inertia_kg_m2"])
                    capacities[name] = _approach_inertia_capacity(row,model)
                row["diameter_corner_inertia_capacity" if "diameter_tolerance" in shaft else "bore_endpoint_inertia_capacity"] = capacities
            requirements[index] = row
        out["minimum_dynamic_motor_torque"] = dict(mechanically_preferred=requirements[target],
                                                  weakest_mechanical=requirements[weak])
    if not approach["passes"]:
        out["status"] = "approach_budget_exceeded" if approach["feasible"] else "approach_infeasible"
        return out
    def reaches(index,extra_delay=0,effective_rate=rate):
        if not effective_rate and index:
            return False
        remaining = available-extra_delay-(index*step/effective_rate if effective_rate else 0)
        return _approach_fits(remaining,approach["profile"],travel,speed,accel)
    first,last = grid["minimum_index"],grid["maximum_index"]
    retention = 1-Fraction(buildup.get("ramp_rate_shortfall_fraction",0)) if worst_case else 1
    def minimum_rate(candidate):
        item = dict(index=candidate,command_n=float(candidate*step),status="no_finite_rate",
                    minimum_nominal_ramp_n_s=None,current_rate_passes=reaches(candidate))
        # Find the first finite binary64 nominal rate satisfying the exact motion-time predicate.
        left,right = 0,0x7fefffffffffffff
        def fits_bits(bits):
            value = struct.unpack(">d",struct.pack(">Q",bits))[0]
            return reaches(candidate,effective_rate=Fraction(value)*retention)
        if not fits_bits(right):
            return item
        while left<right:
            middle = (left+right)//2
            if fits_bits(middle):
                right = middle
            else:
                left = middle+1
        item.update(status="feasible",minimum_nominal_ramp_n_s=struct.unpack(">d",struct.pack(">Q",left))[0])
        return item
    preferred = grid["recommended_index"]
    target = minimum_rate(preferred)
    out["minimum_nominal_ramp_rate"] = dict(mechanically_preferred=target,
            weakest_mechanical=target if preferred==first else minimum_rate(first))
    if not reaches(first):
        out["status"] = "no_ready_command"
        return out
    # All earlier indices take no longer to build force; search indices without enumerating the grid.
    low,high = first,last
    while low<high:
        middle = (low+high+1)//2
        if reaches(middle):
            low = middle
        else:
            high = middle-1
    index = min(grid["recommended_index"],low)
    def delay_limit(candidate):
        # Nonnegative IEEE binary64 values sort by their unsigned bit patterns.
        # At most 63 predicate calls recover the last representable passing increment.
        left = 0
        right = struct.unpack(">Q",struct.pack(">d",abs(buildup["ready_deadline_s"])))[0]
        while left<right:
            middle = (left+right+1)//2
            extra = struct.unpack(">d",struct.pack(">Q",middle))[0]
            if reaches(candidate,Fraction(extra)):
                left = middle
            else:
                right = middle-1
        bound = struct.unpack(">d",struct.pack(">Q",left))[0]
        return dict(index=candidate,command_n=float(candidate*step),maximum_additional_delay_s=bound)
    chosen = delay_limit(index)
    out["additional_controller_delay"] = dict(chosen=chosen,weakest=chosen if first==index else delay_limit(first))
    command = index*step
    ready = _screw_free_approach(drive,command)["force_buildup"]
    if worst_case:
        out["nominal_ready_time_at_recommended_command_s"] = ready["minimum_ready_time_s"]
        ready = ready["worst_case"]
    requested = Fraction(str(approach["force_buildup"]["target_mean_preload_per_jaw_n"]))/step
    out.update(status="feasible",minimum_index=first,maximum_index=low,recommended_index=index,
               recommended_command_n=float(command),recommended_command_decimal_n=_grid_setting(index,grid["step_n"]),
               minimum_ready_time_s=ready["minimum_ready_time_s"],
               specified_command_passes=grid["specified_command_passes"] and requested<=low)
    return out


def _parallel_jaw_demand(force_world,rotation,jaw,payload_com=None):
    normal,mu,preload,spacing,midpoint,radius,pressure,max_force,screw = jaw
    force = rotation.T@force_world
    axial = float(normal@force)
    tangential = math.hypot(*np.cross(normal,force))
    required = .5*(abs(axial)+tangential/mu)
    row = dict(force_tool_n=force.tolist(),signed_normal_force_n=axial,tangential_force_n=tangential,
               tangential_force_per_jaw_n=tangential/2,required_preload_per_jaw_n=required)
    if spacing is not None:
        lever = np.asarray(payload_com)-midpoint
        moment = np.cross(lever,force)
        twist = float(normal@moment)
        # Only the projection along the contact line is outside the two-point wrench space.
        guard = 32*np.finfo(float).eps*math.hypot(*lever)*math.hypot(*force)
        half_tangent = (force-axial*normal)/2
        couple = np.cross(normal,moment)/spacing
        plus,minus = half_tangent+couple,half_tangent-couple
        required = max(math.hypot(*plus)/mu-axial/2,math.hypot(*minus)/mu+axial/2)
        del row["tangential_force_per_jaw_n"]
        row.update(required_preload_per_jaw_n=required,required_moment_tool_nm=moment.tolist(),
                   tangential_force_plus_tool_n=plus.tolist(),tangential_force_minus_tool_n=minus.tolist(),
                   unresisted_torsion_nm=twist,roundoff_guard_nm=float(guard),moment_passes=bool(abs(twist)<=guard))
    if preload is not None:
        row.update(normal_force_plus_n=preload+axial/2,normal_force_minus_n=preload-axial/2,
                   headroom_n=preload-required,passes=preload>=required)
    if spacing is not None:
        row["friction_passes"] = row.get("passes")
        row["passes"] = row["friction_passes"] if row["moment_passes"] else False
    if radius is not None:
        offsets = {"plus":Fraction(axial)/2,"minus":-Fraction(axial)/2}
        shears = {"plus":Fraction(math.hypot(*plus)),"minus":Fraction(math.hypot(*minus))}
        reserves = [Fraction(mu)*(Fraction(preload)+offsets[k])-shears[k] for k in offsets]
        twist_demand = Fraction(abs(twist))
        feasible_force = min(reserves)>=0
        coefficient = Fraction(2,3)*sum(reserves)
        capacity = coefficient*Fraction(radius) if feasible_force else None
        lower = None
        if feasible_force and (coefficient>0 or not twist_demand):
            exact = twist_demand/coefficient if twist_demand else Fraction(0)
            lower = float(exact)
            if Fraction(lower)<exact:
                lower = math.nextafter(lower,math.inf)
        row["pad"] = dict(status="tangential_or_normal_overload" if not feasible_force else
                          "insufficient_torsion" if capacity<twist_demand else "passes",
                          remaining_plus_n=float(reserves[0]),remaining_minus_n=float(reserves[1]),
                          torsion_capacity_nm=None if capacity is None else float(capacity),
                          torsion_margin_nm=None if capacity is None else float(capacity-twist_demand),
                          required_pad_radius_m=lower,passes=bool(capacity is not None and capacity>=twist_demand))
        if pressure is not None:
            pad = row["pad"]
            by_side = {}
            requirements = {"torsion":lower}
            for side in ("plus","minus"):
                compression = max(0,Fraction(preload)+offsets[side])
                radius_sq = compression/(Fraction(math.pi)*Fraction(pressure))
                size = math.sqrt(radius_sq)
                if Fraction(size)**2<radius_sq:
                    size = math.nextafter(size,math.inf)
                demand = compression/(Fraction(math.pi)*Fraction(radius)**2)
                by_side[side] = dict(mean_pressure_pa=float(demand),headroom_pa=float(Fraction(pressure)-demand),
                                     required_radius_m=size,passes=demand<=pressure)
                requirements[f"pressure_{side}"] = size
            lower_bounds = {f"friction_{k}":shears[k]/Fraction(mu)-offsets[k] for k in offsets}
            lower_bounds["coupled_torsion"] = (sum(shears.values())+3*twist_demand/(2*Fraction(radius)))/(2*Fraction(mu))
            pressure_force = Fraction(pressure)*Fraction(math.pi)*Fraction(radius)**2
            upper_bounds = {f"pressure_{k}":pressure_force-offsets[k] for k in offsets}
            if max_force is not None:
                upper_bounds.update({f"jaw_force_{k}":Fraction(max_force)-offsets[k] for k in offsets})
                pad["force_by_side"] = {}
                for k in offsets:
                    reaction = Fraction(preload)+offsets[k]
                    margin = Fraction(max_force)-reaction
                    pad["force_by_side"][k] = dict(normal_force_n=float(reaction),headroom_n=float(margin),passes=margin>=0)
            if screw is not None:
                upper_bounds["screw_motor_torque"] = screw[0]
            lo,hi = max(lower_bounds.values()),min(upper_bounds.values())
            minimum,maximum = float(lo),float(hi)
            if Fraction(minimum)<lo:
                minimum = math.nextafter(minimum,math.inf)
            if Fraction(maximum)>hi:
                maximum = math.nextafter(maximum,-math.inf)
            pad["preload_bounds"] = dict(lower_n=minimum,upper_n=maximum,
                    lower_criteria=[k for k,v in lower_bounds.items() if v==lo],
                    upper_criteria=[k for k,v in upper_bounds.items() if v==hi])
            pad["pressure_by_side"] = by_side
            pad["required_torsion_radius_m"] = lower
            if lower is None:
                pad["governing_radius_criteria"] = [pad["status"] if not feasible_force else "no_torsion_reserve"]
            else:
                combined = max(requirements.values())
                pad["required_pad_radius_m"] = combined
                pad["governing_radius_criteria"] = [name for name,v in requirements.items() if v==combined]
            if not all(v["passes"] for v in by_side.values()):
                if pad["passes"]:
                    pad["status"] = "mean_pressure_exceeded"
                pad["passes"] = False
            if max_force is not None:
                exceeded = [f"jaw_force_{k}" for k,v in pad["force_by_side"].items() if not v["passes"]]
                if exceeded:
                    pad.update(passes=False,status="jaw_force_exceeded",required_pad_radius_m=None,
                               governing_radius_criteria=exceeded)
            if screw is not None and not screw[1]["passes"]:
                if pad["required_pad_radius_m"] is not None:
                    pad["governing_radius_criteria"] = []
                pad["governing_radius_criteria"].append("screw_motor_torque")
                pad.update(passes=False,status="closing_motor_torque_exceeded",required_pad_radius_m=None)
    return row


def _holding_assessment(arm,rows,cases,load,size_payload,com_axis,direction,box,tolerance,path_tolerance=None,capacity_sink=None,motion=None,jaw=None):
    density = get_material(arm.material_id).density_kg_m3
    g = gravity_vector()
    inertia_key = "payload_linear_acceleration_world_m_s2"
    acceleration = load.get(inertia_key,[0,0,0])
    if (not isinstance(acceleration,(list,tuple)) or len(acceleration)!=3 or
            any(type(v) not in (int,float) or not math.isfinite(v) for v in acceleration)):
        raise ValueError("Payload acceleration requires three finite world-frame components in m/s²")
    effective_gravity = g-np.asarray(acceleration)
    names = [j.name for j in arm.actuated_joints()]
    fields = {"tool_mass_kg","tool_com_m","payload_kg","payload_com_m"}
    fixture_fields = {"fixture_mass_kg","fixture_com_m"}
    source_load = load
    block = None
    bolts = _bolt_hardware(load["bolt_hardware"]) if "bolt_hardware" in load else None
    cables = _cable_routes(load["cable_routes"]) if "cable_routes" in load else None
    tethers = _spring_tethers(load["spring_tethers"]) if "spring_tethers" in load else None
    forces = _external_forces(load["external_point_forces"]) if "external_point_forces" in load else None
    if "fixture_block" in load:
        if fixture_fields&load.keys():
            raise ValueError("Choose either fixture_block or measured fixture mass and center")
        block = _fixture_block(load["fixture_block"])
        load = {k:v for k,v in load.items() if k!="fixture_block"}
        load.update(fixture_mass_kg=block["mass_kg"],fixture_com_m=block.get("com_m",block["center_m"]))
    if load.keys()&fixture_fields and not fixture_fields<=load.keys():
        raise ValueError("Supply fixture_mass_kg and fixture_com_m together")
    if not fields<=load.keys() or load.keys()-fields-fixture_fields-{"section_overrides_m","bolt_hardware","cable_routes","cable_clearance","external_point_forces","spring_tethers","spring_tether_path","static_holding_path",inertia_key}:
        raise ValueError("Supply both tool and payload masses and local centers")
    fixed_bodies = [("tool_nm","tool_mass_kg","tool_com_m")]
    if fixture_fields<=load.keys():
        fixed_bodies.append(("fixture_nm","fixture_mass_kg","fixture_com_m"))
    for _,mass,center in [*fixed_bodies,("workpiece_nm","payload_kg","payload_com_m")]:
        if type(load[mass]) not in (int,float) or not math.isfinite(load[mass]) or load[mass]<0:
            raise ValueError("Static masses must be finite and nonnegative")
        if not isinstance(load[center],(tuple,list)) or len(load[center])!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in load[center]):
            raise ValueError("Static load centers must have three finite tool-frame components")
    caps = {}
    for row in rows:
        axis = row["axis"]
        def rating(key):
            v = float(row[key])
            if not math.isfinite(v) or v<0:
                raise ValueError(f"Invalid BOM {key} for {axis}")
            return Fraction(v)
        ratio,factor = rating("ratio"),rating("blocked_output_transfer_factor")
        if ratio<=0 or not 0<factor<=1:
            raise ValueError("Invalid blocked torque transfer factor or ratio")
        scale = ratio*factor
        continuous = rating("motor_continuous_torque_nm")*scale if row.get("motor_continuous_torque_nm") not in (None,"") else None
        caps[axis] = (rating("output_torque_rating_nm"),rating("motor_torque_rating_nm")*scale,continuous,scale)
    poses,all_rows = {},[]
    capacity_rows = {"peak":{},"continuous_proxy":{}}
    coordinate_rows = {"peak":{},"continuous_proxy":{}}
    gradients = {}
    for label,increment in cases.items():
        q = increment["joint_angles_rad"]
        fk = forward_kinematics(arm,q)
        tool = fk.tool
        if motion is not None:
            qd,qdd = motion[label]
            acceleration = _payload_point_acceleration(fk,names,transform_point(tool,load["payload_com_m"]),qd,qdd)
            effective_gravity = g-acceleration
        components = dict(link_self_weight_nm=joint_torques(arm,q,density),
                          drive_housing_nm=[increment["holding_increment_nm"][j] for j in names])
        for component,mass_key,center_key in fixed_bodies:
            point = transform_point(tool,load[center_key])
            components[component] = (-position_jacobian(arm,q,point_world=point).T@g)*load[mass_key]
        hardware_torque = {}
        for group,component,field in ((bolts,"bolts_nm","bolt_holding_nm"),(cables,"cables_nm","cable_holding_nm")):
            if group is None:
                continue
            torques = {}
            for item in group["items"]:
                point = transform_point(tool,item["com_m"])
                vector = (-position_jacobian(arm,q,point_world=point).T@g)*item["mass_kg"]
                torques[item["name"]] = dict(zip(names,map(float,vector)))
            components[component] = [math.fsum(t[axis] for t in torques.values()) for axis in names]
            hardware_torque[field] = torques
        if forces is not None:
            torques = {}
            world = {}
            for item in forces:
                point = transform_point(tool,item["point_m"])
                applied = np.asarray(item["force_n"],dtype=float)
                if item.get("force_frame","tool")=="tool":
                    applied = tool[:3,:3]@applied
                reaction = -position_jacobian(arm,q,point_world=point).T@applied
                torques[item["name"]] = dict(zip(names,map(float,reaction)))
                world[item["name"]] = dict(point_m=point.tolist(),force_n=applied.tolist())
            components["external_forces_nm"] = [math.fsum(t[axis] for t in torques.values()) for axis in names]
            hardware_torque.update(external_force_holding_nm=torques,external_forces_world=world)
        if tethers is not None:
            records = {}
            for item in tethers:
                point,delta,length,stretch,extension,tension = _tether_geometry(tool,item)
                tether_direction = delta/length if length else None
                applied = tension*tether_direction if length else np.zeros(3)
                reaction = -position_jacobian(arm,q,point_world=point).T@applied
                records[item["name"]] = dict(point_world_m=point.tolist(),length_m=length,slack_m=max(0.,-stretch),
                        extension_m=extension,tension_n=tension,direction_world=tether_direction.tolist() if length else None,
                        force_world_n=applied.tolist(),holding_nm=dict(zip(names,map(float,reaction))))
                record = records[item["name"]]
                limits = {}
                for field in ("tension_n","extension_m"):
                    if "max_"+field in item:
                        cap = item["max_"+field]
                        value = record[field]
                        limits[field] = dict(maximum=cap,demand=value,margin=cap-value,passes=value<=cap)
                if limits:
                    record["limits"] = limits
                    record["all_limits_pass"] = all(v["passes"] for v in limits.values())
            hardware_torque["spring_tethers"] = records
            components["tethers_nm"] = [math.fsum(r["holding_nm"][axis] for r in records.values()) for axis in names]
        origin_torque = -position_jacobian(arm,q,point_world=tool[:3,3]).T@effective_gravity
        if inertia_key in load or motion is not None:
            payload_point = transform_point(tool,load["payload_com_m"])
            jac = position_jacobian(arm,q,point_world=payload_point)
            gravity_torque = (-jac.T@g)*load["payload_kg"]
            acceleration_torque = (jac.T@acceleration)*load["payload_kg"]
        com = list(map(Fraction,load["payload_com_m"]))
        mass = Fraction(load["payload_kg"])
        joints = {}
        for i,axis in enumerate(names):
            contributions = {key:float(vector[i]) for key,vector in components.items()}
            bias = sum(map(Fraction,contributions.values()))
            # Translating the point along a tool basis vector changes its
            # linear Jacobian column by joint_axis_world × tool_direction.
            derivatives = [Fraction(float(-np.cross(fk.joint_axes[axis],direction)@effective_gravity)) for direction in tool[:3,:3].T]
            slope = Fraction(float(origin_torque[i]))+sum(c*d for c,d in zip(com,derivatives))
            contributions["workpiece_nm"] = float(mass*slope)
            exact = bias+slope*mass
            signed,required = float(exact),abs(exact)
            gearbox,motor,continuous,scale = caps[axis]
            limit = min(gearbox,motor)
            criteria = [name for name,cap in (("gearbox_output",gearbox),("blocked_motor_peak",motor)) if cap==limit]
            continuous_criteria = ([k for k,v in (("gearbox_output",gearbox),("blocked_motor_continuous_proxy",continuous))
                                    if v==min(gearbox,continuous)] if continuous is not None else [])
            if tolerance is not None:
                gradients[axis,label] = derivatives
            if capacity_sink is not None:
                capacity_sink[1][axis,label] = derivatives
            if size_payload or capacity_sink is not None:
                capacity_rows["peak"][axis,label] = (bias,slope,limit,criteria)
                capacity_rows["continuous_proxy"][axis,label] = (bias,slope,
                        min(gearbox,continuous) if continuous is not None else None,continuous_criteria)
            if com_axis is not None or direction is not None:
                if direction is None:
                    col = "xyz".index(com_axis)
                    derivative = derivatives[col]*mass
                    origin = exact-com[col]*derivative
                else:
                    derivative = mass*sum(value*Fraction(d) for value,d in zip(derivatives,direction))
                    origin = exact
                coordinate_rows["peak"][axis,label] = (origin,derivative,limit,criteria)
                coordinate_rows["continuous_proxy"][axis,label] = (origin,derivative,
                        min(gearbox,continuous) if continuous is not None else None,continuous_criteria)
            row = dict(joint=axis,pose=label,components_nm=contributions,signed_holding_nm=signed,
                       signed_motor_holding_nm=float(Fraction(signed)/scale),gearbox_output_rating_nm=float(gearbox),
                       blocked_motor_peak_output_nm=float(motor),gearbox_headroom_nm=float(gearbox-required),
                       motor_peak_output_headroom_nm=float(motor-required),output_headroom_nm=float(limit-required),
                       limiting_criteria=criteria,passes=required<=limit,utilization=float(required/limit) if limit else None,
                       blocked_motor_continuous_output_nm=float(continuous) if continuous is not None else None,
                       continuous_output_headroom_nm=float(min(gearbox,continuous)-required) if continuous is not None else None,
                       continuous_limiting_criteria=continuous_criteria,continuous_proxy_passes=required<=min(gearbox,continuous) if continuous is not None else None)
            if path_tolerance is not None:
                side = 1 if exact>=0 else -1
                offset = [side*(1 if d>=0 else -1)*t for d,t in zip(derivatives,path_tolerance)]
                delta = mass*sum(v*d for v,d in zip(offset,derivatives))
                worst = exact+delta
                continuous_cap = min(gearbox,continuous) if continuous is not None else None
                row["placement"] = dict(signed_holding_nm=float(worst),payload_com_m=[float(c+d) for c,d in zip(com,offset)],
                        components_nm={**contributions,"workpiece_nm":float(mass*slope+delta)},
                        output_headroom_nm=float(limit-abs(worst)),passes=abs(worst)<=limit,
                        continuous_output_headroom_nm=float(continuous_cap-abs(worst)) if continuous_cap is not None else None,
                        continuous_proxy_passes=abs(worst)<=continuous_cap if continuous_cap is not None else None)
            if inertia_key in load or motion is not None:
                row["workpiece_breakdown_nm"] = dict(gravity=float(gravity_torque[i]),linear_acceleration=float(acceleration_torque[i]))
            joints[axis] = row
            all_rows.append(row)
        poses[label] = dict(joints=joints,passes=all(r["passes"] for r in joints.values()))
        poses[label].update(hardware_torque)
        if jaw is not None and load["payload_kg"]>0:
            poses[label]["jaw_demand"] = _parallel_jaw_demand(-load["payload_kg"]*effective_gravity,tool[:3,:3],jaw,load["payload_com_m"])
        if motion is not None:
            poses[label]["payload_acceleration_world_m_s2"] = acceleration.tolist()
    worst = max(all_rows,key=lambda r:(r["utilization"] is None and not r["passes"],r["utilization"] or 0.))
    least = min(all_rows,key=lambda r:r["output_headroom_nm"])
    known = [r for r in all_rows if r["continuous_proxy_passes"] is not None]
    proxy = False if any(not r["continuous_proxy_passes"] for r in known) else (True if len(known)==len(all_rows) else None)
    result = dict(load=source_load,arm_material=arm.material_id,density_kg_m3=density,poses=poses,
                all_peak_checks_pass=all(r["passes"] for r in all_rows),highest_peak_utilization=worst,
                least_peak_output_headroom=least,all_continuous_proxy_checks_pass=proxy,
                least_continuous_proxy_headroom=min(known,key=lambda r:r["continuous_output_headroom_nm"],default=None))
    if tethers is not None:
        ratings = {}
        unrated = []
        for item in tethers:
            name = item["name"]
            criteria = {}
            for field in ("tension_n","extension_m"):
                if "max_"+field not in item:
                    continue
                rows_by_pose = {label:p["spring_tethers"][name]["limits"][field] for label,p in poses.items()}
                worst = min(rows_by_pose.values(),key=lambda row:row["margin"])
                criteria[field] = dict(**worst,governing_poses=[k for k,v in rows_by_pose.items() if v["margin"]==worst["margin"]])
            if criteria:
                ratings[name] = dict(criteria=criteria,passes=all(row["passes"] for row in criteria.values()))
            else:
                unrated.append(name)
        result["spring_tether_limits"] = dict(tethers=ratings,unrated_tethers=unrated,
                                              all_limits_pass=all(v["passes"] for v in ratings.values()) if ratings else None)
    if "spring_tether_path" in load:
        result["spring_tether_path"] = _sample_tether_path(arm,cases,tethers,load["spring_tether_path"])
    if bolts is not None:
        result["bolt_hardware"] = bolts
    if cables is not None:
        result["cable_routes"] = cables
    if "cable_clearance" in load:
        result["cable_clearance"] = _cable_clearance(cables,load["cable_clearance"])
    if block is not None:
        result["fixture_block"] = block
    if capacity_sink is not None:
        for mode in capacity_rows:
            capacity_sink[0][mode].update(capacity_rows[mode])
    studies = []
    if size_payload:
        studies.append(("payload_capacity",capacity_rows,"payload_kg",{}))
    if com_axis is not None or direction is not None:
        metadata = dict(fixed_payload_kg=load["payload_kg"],reference_payload_com_m=load["payload_com_m"])
        if direction is None:
            studies.append(("payload_com_capacity",coordinate_rows,"coordinate_m",dict(metadata,axis=com_axis)))
        else:
            studies.append(("payload_com_direction_capacity",coordinate_rows,"distance_m",dict(metadata,unit_direction_tool=direction)))
    for field,modes,unit,study in studies:
        for mode,constraints in modes.items():
            study[mode] = _range_by_joint(constraints,unit)
        if field=="payload_com_direction_capacity" and box is not None:
            study["fixture_box"] = _fixture_box_study(box,load["payload_com_m"],direction,modes)
        if tolerance is not None and field in ("payload_capacity","payload_com_direction_capacity"):
            varying_mass = field=="payload_capacity"
            study["placement_tolerance"] = _robust_placement(load["payload_com_m"],direction,modes,gradients,tolerance,
                    None if varying_mass else box,unit=unit,gradient_scale=1 if varying_mass else Fraction(load["payload_kg"]))
        result[field] = study
    return result



def _mount_cases(arm,mounts,checked):
    joints = arm.actuated_joints()
    names = [j.name for j in joints]
    gravity = gravity_vector()
    cases = {}
    for label,q in checked.items():
        fk = forward_kinematics(arm,q)
        total = np.zeros(len(joints))
        contributions = {}
        for j in joints:
            mount = mounts[j.name]
            local = j.origin_transform()[:3,3]+np.asarray(mount["offset_parent_m"])
            if j.parent is None:
                world,torque = local,np.zeros(len(joints))
            else:
                world = transform_point(fk.link_transforms[j.parent],local)
                jac = position_jacobian(arm,q,point_world=world,link_name=j.parent)
                torque = -jac.T@(mount["mass_kg"]*gravity)
            total += torque
            contributions[j.name] = dict(com_world_m=world.tolist(),holding_increment_nm=dict(zip(names,torque.tolist())))
        cases[label] = dict(joint_angles_rad=q,holding_increment_nm=dict(zip(names,total.tolist())),drives=contributions)
    return cases


def _quintic_speed_ratings(rows,names,poses,path,durations,departures=None):
    def verdict(values):
        return False if False in values else None if None in values else True
    def ceil_seconds(time):
        value = float(time)
        return math.nextafter(value,math.inf) if Fraction(str(value))<time else value
    by_name = {r["axis"]:r for r in rows}
    elapsed = Fraction(0)
    segments = []
    for index,(start,end,duration) in enumerate(zip(path,path[1:],durations)):
        T = Fraction(str(duration))
        axes = {}
        bounds = {}
        missing,blocked = [],[]
        for i,axis in enumerate(names):
            row = by_name[axis]
            delta = Fraction(str(poses[end][i]))-Fraction(str(poses[start][i]))
            speed_time = delta*Fraction(15,8)
            checks = {}
            for side,field,factor in (("output","output_speed_rating_rad_s",1),("motor","motor_max_speed_rad_s",Fraction(str(row["ratio"])))):
                numerator = factor*speed_time
                demand = numerator/T
                raw = row.get(field)
                item = dict(signed_peak_rad_s=float(demand),peak_rad_s=float(abs(demand)))
                if raw is None or raw=="":
                    missing.append((axis,side))
                    item.update(rating_rad_s=None,margin_rad_s=None,passes=None,minimum_duration_s=None)
                else:
                    try:
                        rating = Fraction(str(raw))
                    except (ValueError,ZeroDivisionError) as exc:
                        raise ValueError(f"Invalid {field} on {axis}") from exc
                    if rating<0:
                        raise ValueError("Speed ratings must be nonnegative")
                    lower = abs(numerator)/rating if rating else (None if numerator else Fraction(0))
                    if lower is None:
                        blocked.append((axis,side))
                    else:
                        bounds[axis,side] = lower
                    item.update(rating_rad_s=float(rating),margin_rad_s=float(rating-abs(demand)),passes=abs(demand)<=rating,
                                minimum_duration_s=None if lower is None else ceil_seconds(lower))
                checks[side] = item
            axes[axis] = checks
        statuses = {s:verdict([v[s]["passes"] for v in axes.values()]) for s in ("output","motor")}
        lower = max(bounds.values(),default=Fraction(0))
        def labels(keys):
            return [dict(joint=j,side=s) for j,s in keys]
        segments.append(dict(segment_index=index,start=start,end=end,duration_s=float(T),peak_time_s=float((departures[index] if departures is not None else elapsed)+T/2),
                by_joint=axes,output_passes=statuses["output"],motor_passes=statuses["motor"],passes=verdict(list(statuses.values())),
                minimum_duration_s=None if missing or blocked else ceil_seconds(lower),
                minimum_duration_status="infeasible" if blocked else "unassessed" if missing else "feasible",
                governing_limits=labels(blocked or [k for k,v in bounds.items() if v==lower]),
                missing_ratings=labels(missing)))
        elapsed += T
    return dict(segments=segments,**{k:verdict([v[k] for v in segments]) for k in ("output_passes","motor_passes","passes")})


def _timed_envelope_inputs(spec,inertias,by_axis):
    settings = spec.get("motor_running_envelopes",{})
    if "motor_running_envelopes" in spec and (not isinstance(settings,dict) or not settings or settings.keys()-inertias.keys()):
        raise ValueError("Motor running envelopes require named axes with explicit rotor inertias")
    result = {}
    for axis,part in settings.items():
        allowed = {"motor_running_curve","motor_braking_curve","running_transfer_efficiency","backdrive_transfer_efficiency"}
        if not isinstance(part,dict) or part.keys()-allowed:
            raise ValueError("Unexpected timed motor envelope fields")
        primary = _running_curve(part)
        braking = _running_curve({"motor_running_curve":part["motor_braking_curve"]}) if "motor_braking_curve" in part else None
        drive = by_axis[axis]
        eta = part.get("running_transfer_efficiency",drive.get("running_transfer_efficiency"))
        back = part.get("backdrive_transfer_efficiency",eta)
        if any(isinstance(v,bool) or v is None or v=="" or not 0<float(v)<=1 for v in (eta,back)):
            raise ValueError("Supply running transmission efficiencies in (0,1]")
        result[axis] = (primary,braking,(float(eta),float(back),float(drive["blocked_output_transfer_factor"])))
    return result


def _timed_curve_point(settings,output,alpha,speed,ratio,inertia):
    primary,braking,transfer = settings
    point = _motor_point(output,alpha,speed,ratio,inertia,0.,transfer)
    power = point["motor_nm"]*ratio*speed
    mode = "stationary" if speed==0 else "braking" if power<0 else "driving" if power>0 else "zero_torque"
    use_braking = mode=="braking"
    curve = braking if use_braking else primary
    magnitude = abs(Fraction(ratio)*Fraction(speed))
    if not curve:
        check = dict(status="missing_curve",passes=None,available_nm=None,spare_nm=None)
    elif magnitude<curve[0][0]:
        check = dict(status="outside_speed_range",passes=False,available_nm=None,spare_nm=None)
    else:
        check,_,_ = _shaft_curve_check(curve,ratio,speed,point,0.)
    return dict(**point,**check,motor_power_mode=mode,signed_shaft_power_w=power,
                shaft_speed_rad_s=ratio*speed,rating_curve="braking" if use_braking else "primary")


def _static_holding_path(arm,rows,mounts,checked,load):
    spec = load["static_holding_path"]
    required = {"waypoints","intervals_per_segment"}
    if not isinstance(spec,dict) or not required<=spec.keys() or spec.keys()-required-{"payload_com_tolerance_m","size_payload","segment_durations_s","motor_rotor_inertia_kg_m2","motor_running_envelopes","waypoint_dwell_s","payload_pickup","payload_release","parallel_jaw_grasp"}:
        raise ValueError("Static holding path requires named waypoints and intervals per segment")
    size = spec.get("size_payload",False)
    if type(size) is not bool:
        raise ValueError("Path size_payload must be a boolean")
    modes,gradients,sites = {"peak":{},"continuous_proxy":{}},{},{}
    path,n = spec["waypoints"],spec["intervals_per_segment"]
    if (not isinstance(path,list) or len(path)<2 or any(not isinstance(v,str) or v not in checked for v in path)
            or type(n) is not int or n<1 or n>1000 or (len(path)-1)*n>10000):
        raise ValueError("Static holding path needs known waypoints and 1–1000 intervals per segment, up to 10001 sites")
    # Geometry-only reports and named path requests need no replay per sample.
    loads = {k:v for k,v in load.items() if k not in ("static_holding_path","spring_tether_path","cable_clearance")}
    peaks = {j.name:{} for j in arm.actuated_joints()}
    tol = None
    robust = {axis:{} for axis in peaks}
    if "payload_com_tolerance_m" in spec:
        v = spec["payload_com_tolerance_m"]
        if (not isinstance(v,(list,tuple)) or len(v)!=3 or
                any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in v)):
            raise ValueError("Path payload center tolerance requires three finite nonnegative half widths")
        tol = list(map(Fraction,v))
    durations = spec.get("segment_durations_s")
    if "segment_durations_s" in spec:
        if (not isinstance(durations,(list,tuple)) or len(durations)!=len(path)-1 or
                any(type(t) not in (int,float) or not math.isfinite(t) or t<=0 for t in durations)):
            raise ValueError("Provide one positive finite duration per segment")
        if "payload_linear_acceleration_world_m_s2" in load or (tol is not None and any(tol)):
            raise ValueError("Timed payload acceleration requires a fixed center and excludes prescribed acceleration")
    jaw = None
    grasp_worst = None
    torsion_worst = None
    pad_worst = least_pad_margin = None
    pressure_worst = {}
    force_worst = {}
    preload_lo = preload_hi = None
    largest_radius = -1.
    all_moments_pass = True
    grasp_sites = 0
    if "parallel_jaw_grasp" in spec:
        if durations is None:
            raise ValueError("Timed parallel-jaw grasp assessment requires segment durations")
        jaw = _parallel_jaw_inputs(spec["parallel_jaw_grasp"])
    dwells = spec.get("waypoint_dwell_s",[0]*len(path))
    if "waypoint_dwell_s" in spec and (
            durations is None or not isinstance(dwells,(list,tuple)) or len(dwells)!=len(path)
            or any(type(t) not in (int,float) or not math.isfinite(t) or t<0 for t in dwells)):
        raise ValueError("Timed paths require one nonnegative finite dwell per waypoint occurrence")
    events = {}
    if "payload_pickup" in spec and "payload_release" not in spec:
        raise ValueError("A pickup requires a subsequent release waypoint")
    dwells = list(dwells)
    for kind in ("pickup","release"):
        if f"payload_{kind}" not in spec:
            continue
        event = spec[f"payload_{kind}"]
        before,after = f"pre_{kind}_dwell_s",f"post_{kind}_dwell_s"
        if (durations is None or size or not isinstance(event,dict) or event.keys()!={"waypoint_index",before,after}):
            raise ValueError(f"Timed payload {kind} requires an index and two dwell durations and excludes path mass sizing")
        waypoint = event["waypoint_index"]
        if type(waypoint) is not int or not 0<waypoint<len(path)-1:
            raise ValueError(f"Payload {kind} must occur at an intermediate waypoint")
        if events and waypoint<=max(events):
            raise ValueError("The pickup visit must precede release")
        if dwells[waypoint]!=0:
            raise ValueError(f"Specify {kind} dwell only through {before} and {after}")
        if any(type(t) not in (int,float) or not math.isfinite(t) or t<0 for t in (event[before],event[after])):
            raise ValueError(f"Payload {kind} hold durations must be finite and nonnegative")
        pre,post = Fraction(str(event[before])),Fraction(str(event[after]))
        events[waypoint] = (kind,pre)
        dwells[waypoint] = pre+post
    arrivals,departures = [],[]
    if durations is not None:
        durations = [Fraction(str(t)) for t in durations]
        dwells = [Fraction(str(t)) for t in dwells]
        for i,dwell in enumerate(dwells):
            arrivals.append(departures[-1]+durations[i-1] if i else Fraction(0))
            departures.append(arrivals[-1]+dwell)
    inertias = spec.get("motor_rotor_inertia_kg_m2",{})
    if "motor_rotor_inertia_kg_m2" in spec and (
            durations is None or not isinstance(inertias,dict) or not inertias or inertias.keys()-peaks.keys()
            or any(type(v) not in (float,int) or not math.isfinite(v) or v<0 for v in inertias.values())):
        raise ValueError("Rotor inertia requires segment durations and named axes with finite nonnegative kg m²")
    rotor_peaks = {axis:{} for axis in inertias}
    drive_rows = {row["axis"]:row for row in rows}
    envelopes = _timed_envelope_inputs(spec,inertias,drive_rows)
    running = {axis:{} for axis in envelopes}
    square_integrals = {axis:Fraction(0) for axis in envelopes}
    dwell_integrals = {axis:Fraction(0) for axis in envelopes}
    dwell_records = {axis:[] for axis in envelopes}
    last_square = {}
    axis_indices = {axis:i for i,axis in enumerate(peaks)}
    loaded = "payload_pickup" not in spec
    for index,(start,end) in enumerate(zip(path,path[1:])):
        a,b = np.array(checked[start]),np.array(checked[end])
        if index in events:
            loaded = events[index][0]=="pickup"
        segment_loads = loads if loaded else dict(loads,payload_kg=0.)
        for first in range(0 if index==0 or index in events else 1,n+1,32):
            samples,motion = {},{}
            for i in range(first,min(n+1,first+32)):
                t = i/n
                label = str(index*n+i)
                progress = t
                if durations is not None:
                    duration = float(durations[index])
                    progress = t**3*(10+t*(-15+6*t))
                    qd = (b-a)*(30*t*t*(1-t)**2)/duration
                    qdd = (b-a)*(60*t*(1-t)*(1-2*t))/duration/duration
                    if not np.all(np.isfinite(qd)) or not np.all(np.isfinite(qdd)):
                        raise ValueError("Segment duration produces nonfinite motion")
                    motion[label] = (qd,qdd)
                samples[label] = (a if i==0 else b if i==n else (1-progress)*a+progress*b).tolist()
                if size:
                    sites[label] = dict(segment_index=index,start=start,end=end,fraction=t,joint_angles_rad=samples[label])
            poses = _mount_cases(arm,mounts,samples)
            study = _holding_assessment(arm,rows,poses,segment_loads,False,None,None,None,None,tol,(modes,gradients) if size else None,motion if durations is not None else None,jaw)
            for label,record in study["poses"].items():
                timing = {}
                if durations is not None:
                    step = int(label)-index*n
                    time_fraction = step/n
                    sample_time = departures[index]+durations[index]*Fraction(step,n) if int(label) else arrivals[0]
                    if step==0 and index in events:
                        sample_time = arrivals[index]+events[index][1]
                    timing = dict(time_s=float(sample_time),time_fraction=time_fraction,
                                  payload_acceleration_world_m_s2=record["payload_acceleration_world_m_s2"])
                    if events:
                        timing["payload_kg"] = segment_loads["payload_kg"]
                    if size:
                        sites[label].update(timing)
                if "jaw_demand" in record:
                    grasp_sites += 1
                    point = record["jaw_demand"]
                    witness = dict(**point,**timing,segment_index=index,start=start,end=end,
                                   fraction=time_fraction,joint_angles_rad=samples[label])
                    witness["payload_kg"] = segment_loads["payload_kg"]
                    if grasp_worst is None or point["required_preload_per_jaw_n"]>grasp_worst["required_preload_per_jaw_n"]:
                        grasp_worst = witness
                    if "moment_passes" in point:
                        all_moments_pass &= point["moment_passes"]
                        if torsion_worst is None or abs(point["unresisted_torsion_nm"])>abs(torsion_worst["unresisted_torsion_nm"]):
                            torsion_worst = witness
                    if "pad" in point:
                        pad = point["pad"]
                        radius = pad["required_pad_radius_m"]
                        demand = math.inf if radius is None else radius
                        if demand>largest_radius:
                            largest_radius,pad_worst = demand,witness
                        if "preload_bounds" in pad:
                            bounds = pad["preload_bounds"]
                            site = dict(**timing,segment_index=index,start=start,end=end,fraction=time_fraction,
                                        joint_angles_rad=samples[label])
                            if preload_lo is None or bounds["lower_n"]>preload_lo["bound_n"]:
                                preload_lo = dict(**site,bound_n=bounds["lower_n"],criteria=bounds["lower_criteria"])
                            if preload_hi is None or bounds["upper_n"]<preload_hi["bound_n"]:
                                preload_hi = dict(**site,bound_n=bounds["upper_n"],criteria=bounds["upper_criteria"])
                        for side,reading in pad.get("pressure_by_side",{}).items():
                            normal_load = point[f"normal_force_{side}_n"]
                            if side not in pressure_worst or normal_load>pressure_worst[side]["normal_force_n"]:
                                pressure_worst[side] = dict(**reading,normal_force_n=normal_load,**timing,
                                        segment_index=index,fraction=time_fraction,start=start,end=end,joint_angles_rad=samples[label])
                        for side,reading in pad.get("force_by_side",{}).items():
                            # Either side has constant preload plus half the signed axial force.
                            axial_contribution = point["signed_normal_force_n"] if side=="plus" else -point["signed_normal_force_n"]
                            if side not in force_worst or axial_contribution>force_worst[side][0]:
                                force_worst[side] = (axial_contribution,dict(**reading,side=side,**timing,
                                        segment_index=index,start=start,end=end,fraction=time_fraction,joint_angles_rad=samples[label]))
                        margin = pad["torsion_margin_nm"]
                        if margin is not None and (least_pad_margin is None or margin<least_pad_margin["pad"]["torsion_margin_nm"]):
                            least_pad_margin = witness
                for axis,r in record["joints"].items():
                    if axis in inertias:
                        drive = drive_rows[axis]
                        ratio = float(drive["ratio"])
                        alpha = float(motion[label][1][axis_indices[axis]])
                        shaft_inertia = inertias[axis]*ratio*alpha
                        output = r["signed_holding_nm"]
                        shaft_load = output/ratio
                        if axis in envelopes:
                            speed = float(motion[label][0][axis_indices[axis]])
                            point = _timed_curve_point(envelopes[axis],output,alpha,speed,ratio,inertias[axis])
                            squared = Fraction(point["motor_nm"])**2
                            if axis in last_square and step!=0:
                                # Shared endpoint is visited once, then reused with the next segment's dt.
                                dt = durations[index]/n
                                square_integrals[axis] += dt*(last_square[axis]+squared)/2
                            last_square[axis] = squared
                            if ("waypoint_dwell_s" in spec or events) and step in (0,n):
                                waypoint = index+(step==n)
                                arrival,departure = arrivals[waypoint],departures[waypoint]
                                phase = {}
                                if events:
                                    phase["payload_kg"] = segment_loads["payload_kg"]
                                    if waypoint in events:
                                        kind,pre = events[waypoint]
                                        if step==n:
                                            departure = arrival+pre
                                            phase[f"{kind}_phase"] = f"before_{kind}"
                                        else:
                                            arrival += pre
                                            phase[f"{kind}_phase"] = f"after_{kind}"
                                amount = squared*(departure-arrival)
                                dwell_integrals[axis] += amount
                                dwell_records[axis].append(dict(waypoint_index=waypoint,waypoint=path[waypoint],
                                        arrival_s=float(arrival),departure_s=float(departure),**phase,
                                        duration_s=float(departure-arrival),signed_motor_torque_nm=point["motor_nm"],
                                        squared_torque_nm2_s=float(amount)))
                            witness = dict(**point,**timing,segment_index=index,start=start,end=end,
                                           fraction=time_fraction,joint_angles_rad=samples[label])
                            axis_result = running[axis]
                            if point["motor_power_mode"]=="braking":
                                prior = axis_result.get("peak_braking_demand")
                                if prior is None or abs(point["motor_nm"])>abs(prior["motor_nm"]):
                                    axis_result["peak_braking_demand"] = witness
                            # A witnessed failure takes precedence over unknown coverage.
                            def severity(w):
                                return (0 if w["passes"] is False else 1 if w["passes"] is None else 2,
                                        -math.inf if w["spare_nm"] is None else w["spare_nm"])
                            if "curve" not in axis_result or severity(witness)<severity(axis_result["curve"]):
                                axis_result["curve"] = witness
                            if point["spare_nm"] is not None and (
                                    "worst_covered" not in axis_result or point["spare_nm"]<axis_result["worst_covered"]["spare_nm"]):
                                axis_result["worst_covered"] = witness
                            axis_result["all_samples_covered"] = (axis_result.get("all_samples_covered",True)
                                                                  and point["available_nm"] is not None)
                            cap = float(drive["motor_torque_rating_nm"])
                            spare = cap-abs(point["motor_nm"])
                            if "motor_peak" not in axis_result or spare<axis_result["motor_peak"]["headroom_nm"]:
                                axis_result["motor_peak"] = {k:v for k,v in witness.items()
                                                             if k not in ("status","passes","available_nm","spare_nm","required_nm")}
                                axis_result["motor_peak"].update(rating_nm=cap,headroom_nm=spare,passes=spare>=0)
                        for side,demand,limit in (
                                ("motor_peak",shaft_load+shaft_inertia,float(drive["motor_torque_rating_nm"])),
                                ("gearbox_output",output,r["gearbox_output_rating_nm"])):
                            margin = limit-abs(demand)
                            previous = rotor_peaks[axis].get(side)
                            if previous is None or margin<previous["headroom_nm"]:
                                rotor_peaks[axis][side] = dict(segment_index=index,start=start,end=end,
                                        **timing,fraction=time_fraction,joint_angles_rad=samples[label],
                                        joint_acceleration_rad_s2=alpha,gearbox_output_load_nm=output,
                                        ideal_motor_load_nm=shaft_load,motor_rotor_torque_nm=shaft_inertia,
                                        output_equivalent_rotor_torque_nm=ratio*shaft_inertia,signed_demand_nm=demand,
                                        rating_nm=limit,headroom_nm=margin,passes=margin>=0)
                    variants = [(peaks,r)]
                    if tol is not None:
                        variants.append((robust,{**r,**r["placement"]}))
                    for target,r in variants:
                        for mode in ("peak","continuous_proxy"):
                            peak = mode=="peak"
                            headroom = r["output_headroom_nm" if peak else "continuous_output_headroom_nm"]
                            current = target[axis].get(mode)
                            if headroom is None:
                                target[axis][mode] = None
                            elif current is None or headroom<current["headroom_nm"]:
                                limit = min(r["gearbox_output_rating_nm"],r["blocked_motor_peak_output_nm" if peak else "blocked_motor_continuous_output_nm"])
                                signed = r["signed_holding_nm"]
                                target[axis][mode] = dict(**timing,segment_index=index,start=start,end=end,fraction=(int(label)-index*n)/n,
                                        joint_angles_rad=samples[label],signed_holding_nm=signed,components_nm=r["components_nm"],
                                        limit_nm=limit,headroom_nm=headroom,utilization=abs(signed)/limit if limit else None,
                                        limiting_criteria=r["limiting_criteria" if peak else "continuous_limiting_criteria"],
                                        passes=r["passes" if peak else "continuous_proxy_passes"])
                                if target is robust:
                                    target[axis][mode]["payload_com_m"] = r["payload_com_m"]
    def summary(peaks):
        rated = [p["continuous_proxy"] for p in peaks.values() if p["continuous_proxy"] is not None]
        continuous = False if any(not r["passes"] for r in rated) else True if len(rated)==len(peaks) else None
        return dict(by_joint=peaks,
                    all_peak_checks_pass=all(p["peak"]["passes"] for p in peaks.values()),
                    all_continuous_proxy_checks_pass=continuous)
    result = dict(inputs=spec,samples_evaluated=(len(path)-1)*n+1,**summary(peaks))
    if jaw is not None:
        result["parallel_jaw_grasp"] = dict(inputs=spec["parallel_jaw_grasp"],jaw_normal_tool_unit=jaw[0].tolist(),
                loaded_samples_assessed=grasp_sites,worst_demand=grasp_worst,
                passes=grasp_worst.get("passes") if grasp_worst is not None else None)
        if jaw[3] is not None:
            friction = grasp_worst["friction_passes"] if grasp_sites else None
            result["parallel_jaw_grasp"].update(worst_torsion=torsion_worst,friction_passes=friction,
                    moment_passes=all_moments_pass if grasp_sites else None,passes=friction if all_moments_pass else False)
        if jaw[5] is not None:
            result["parallel_jaw_grasp"]["soft_finger_pad"] = dict(radius_m=jaw[5],worst_radius_demand=pad_worst,
                    required_pad_radius_m=pad_worst["pad"]["required_pad_radius_m"] if grasp_sites else None,
                    least_torsion_margin=least_pad_margin,passes=pad_worst["pad"]["passes"] if grasp_sites else None)
            if jaw[6] is not None:
                result["parallel_jaw_grasp"]["soft_finger_pad"]["pressure"] = dict(maximum_mean_pressure_pa=jaw[6],
                        by_side=pressure_worst,passes=all(v["passes"] for v in pressure_worst.values()) if grasp_sites else None)
                if jaw[8] is not None:
                    result["parallel_jaw_grasp"]["soft_finger_pad"]["opposed_screw_drive"] = dict(jaw[8][1])
                if jaw[7] is not None:
                    force_records = {side:v[1] for side,v in force_worst.items()}
                    governing = max(force_worst.values(),key=lambda v:v[0])[1] if grasp_sites else None
                    result["parallel_jaw_grasp"]["soft_finger_pad"]["jaw_force"] = dict(max_jaw_force_n=jaw[7],
                            by_side=force_records,governing_witness=governing,passes=governing["passes"] if grasp_sites else None)
                lower = preload_lo["bound_n"] if grasp_sites else None
                upper = preload_hi["bound_n"] if grasp_sites else None
                feasible = lower<=upper if grasp_sites else None
                result["parallel_jaw_grasp"]["soft_finger_pad"]["constant_preload_interval"] = dict(
                        status="unassessed" if not grasp_sites else "feasible" if feasible else "infeasible",
                        feasible=feasible,minimum_preload_per_jaw_n=lower,maximum_preload_per_jaw_n=upper,
                        lower_witness=preload_lo,upper_witness=preload_hi,
                        specified_preload_passes=lower<=jaw[2]<=upper if grasp_sites else None)
                if {"preload_tolerance_n","preload_step_n"} & spec["parallel_jaw_grasp"].keys():
                    interval = result["parallel_jaw_grasp"]["soft_finger_pad"]["constant_preload_interval"]
                    interval["command_tracking"] = _preload_command_range(lower,upper,
                            spec["parallel_jaw_grasp"].get("preload_tolerance_n",0),jaw[2])
                    if "preload_step_n" in spec["parallel_jaw_grasp"]:
                        tracking = interval["command_tracking"]
                        tracking["command_grid"] = _preload_command_grid(tracking,spec["parallel_jaw_grasp"]["preload_step_n"],jaw[2])
                        if jaw[8] is not None:
                            drive = jaw[8][1]
                            approach = drive.get("free_approach",{})
                            if "force_buildup" in approach:
                                grid = tracking["command_grid"]
                                grid["ready_selection"] = _ready_command_selection(grid,drive["inputs"],approach)
    result["samples_evaluated"] += len(events)
    for waypoint,(kind,pre) in events.items():
        result[f"payload_{kind}"] = dict(waypoint_index=waypoint,waypoint=path[waypoint],
                time_s=float(arrivals[waypoint]+pre),payload_before_kg=loads["payload_kg"] if kind=="release" else 0.,
                payload_after_kg=loads["payload_kg"] if kind=="pickup" else 0.)
    if durations is not None:
        result["speed_ratings"] = _quintic_speed_ratings(rows,list(peaks),checked,path,durations,departures)
    if rotor_peaks:
        result["rotor_torque"] = dict(by_joint=rotor_peaks,
                motor_peak_passes=all(v["motor_peak"]["passes"] for v in rotor_peaks.values()),
                gearbox_output_passes=all(v["gearbox_output"]["passes"] for v in rotor_peaks.values()))
    if running:
        total_time = departures[-1]
        for axis,entry in running.items():
            raw = drive_rows[axis].get("motor_continuous_torque_nm")
            rating = None if raw in ("",None) else Fraction(float(raw))
            integral = square_integrals[axis]+dwell_integrals[axis]
            mean_square = integral/total_time
            rms = math.sqrt(mean_square)
            entry["rms"] = dict(duration_s=float(total_time),integrated_squared_torque_nm2_s=float(integral),
                                motion_duration_s=float(sum(durations)),dwell_duration_s=float(sum(dwells)),
                                motion_squared_torque_nm2_s=float(square_integrals[axis]),
                                dwell_squared_torque_nm2_s=float(dwell_integrals[axis]),dwells=dwell_records[axis],
                                rms_motor_torque_nm=rms,continuous_rating_nm=None if rating is None else float(rating),
                                headroom_nm=None if rating is None else float(rating)-rms,
                                passes=None if rating is None else mean_square<=rating**2)
        continuous = [r["rms"]["passes"] for r in running.values()]
        statuses = [r["curve"]["passes"] for r in running.values()]
        result["rotor_torque"]["running_envelopes"] = dict(by_joint=running,
                continuous_rms_passes=False if False in continuous else None if None in continuous else True,
                curve_passes=False if False in statuses else None if None in statuses else True,
                motor_peak_passes=all(r["motor_peak"]["passes"] for r in running.values()))
    if tol is not None:
        result["placement_tolerance"] = dict(half_widths_m=spec["payload_com_tolerance_m"],payload_kg=load["payload_kg"],
                                             reference_payload_com_m=load["payload_com_m"],**summary(robust))
    if size:
        center = load["payload_com_m"]
        if tol is None:
            capacity = {mode:_payload_range(constraints) for mode,constraints in modes.items()}
        else:
            limits = _robust_placement(center,None,modes,gradients,spec["payload_com_tolerance_m"],None,
                                       unit="payload_kg",gradient_scale=1,per_joint=False)
            capacity = {mode:limits[mode] for mode in modes}
        for entry in capacity.values():
            for field in ("lower_witnesses","upper_witnesses","constant_overloads","missing_ratings"):
                for witness in entry[field]:
                    witness.update(sites[witness.pop("pose")])
                    if field!="missing_ratings":
                        offset = witness.get("offset_tool_m",[0,0,0])
                        witness["payload_com_m"] = [c+t for c,t in zip(center,offset)]
        result["payload_capacity"] = capacity
    return result


def drive_mount_gravity(bom_rows,masses,poses,*,static_loads=None,size_static_payload=False,size_payload_com_axis=None,size_payload_com_direction=None,payload_com_box_m=None,payload_com_tolerance_m=None,check_fixture_flange=False,hole_position_tolerance_yz_m=None,hole_diameter_oversize_m=None,flange_outer_radius_m=None,flange_inner_radius_m=None,fastener_fit=None,check_plate_footprint=False):
    if check_plate_footprint and fastener_fit is None:
        raise ValueError("Plate footprint check requires fastener fit")
    if fastener_fit is not None and static_loads is None:
        raise ValueError("Fastener fit requires static loads with a drilled fixture block")
    if check_fixture_flange and static_loads is None:
        raise ValueError("Flange projection requires static loads")
    unused_bore_options = not check_fixture_flange and any(v is not None for v in (hole_position_tolerance_yz_m,hole_diameter_oversize_m,flange_inner_radius_m))
    unused_outer_radius = flange_outer_radius_m is not None and not (check_fixture_flange or check_plate_footprint)
    if unused_bore_options or unused_outer_radius:
        raise ValueError("Hole tolerances and flange radii require flange projection")
    if payload_com_tolerance_m is not None:
        t = payload_com_tolerance_m
        if ((size_payload_com_direction is None and not size_static_payload) or not isinstance(t,(list,tuple)) or len(t)!=3 or
                any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in t)):
            raise ValueError("Placement tolerance requires payload mass or direction sizing and three nonnegative finite half widths")
    if payload_com_box_m is not None:
        box = payload_com_box_m
        if (size_payload_com_direction is None or not isinstance(box,(list,tuple)) or len(box)!=6
                or any(type(v) not in (float,int) or not math.isfinite(v) for v in box)
                or any(a>b for a,b in zip(box[:3],box[3:]))):
            raise ValueError("A fixture box requires a CoM direction and six finite coordinates with ordered minima and maxima")
    direction = None
    if size_payload_com_direction is not None:
        if static_loads is None or size_payload_com_axis is not None:
            raise ValueError("Directional sizing requires static loads and a single CoM sizing mode")
        v = size_payload_com_direction
        if not isinstance(v,(list,tuple)) or len(v)!=3 or any(type(d) not in (float,int) or not math.isfinite(d) for d in v) or not any(v):
            raise ValueError("Specify a nonzero tool-frame direction with three finite components")
        scale = max(map(abs,v))
        scaled = [d/scale for d in v]
        norm = math.hypot(*scaled)
        direction = [d/norm for d in scaled]
    if size_payload_com_axis is not None and (size_payload_com_axis not in ("x","y","z") or static_loads is None):
        raise ValueError("Payload CoM sizing requires static loads and one axis x, y or z")
    if size_static_payload and static_loads is None:
        raise ValueError("Static payload sizing requires explicit static loads")
    if static_loads is not None and not isinstance(static_loads,dict):
        raise ValueError("Static loads must be an object")
    arm,parts,geometry = _arm_and_parts(bom_rows,(static_loads or {}).get("section_overrides_m"))
    joints = arm.actuated_joints()
    names = [j.name for j in joints]
    if not isinstance(masses,dict) or set(masses)!={"axes"} or not isinstance(masses["axes"],dict) or set(masses["axes"])!=set(names):
        raise ValueError("Provide mass records for all six BOM axes")
    mounts = {}
    for j in joints:
        record = masses["axes"][j.name]
        if not isinstance(record,dict) or not {"mass_kg","drive"}<=record.keys() or record.keys()-{"mass_kg","drive","offset_parent_m"}:
            raise ValueError("Each mass record needs drive and mass_kg, with optional offset_parent_m")
        name = record["drive"]
        if not isinstance(name,str) or _drive_identity(name)!=parts[j.name]:
            raise ValueError(f"Drive name does not match BOM axis {j.name}")
        mass = record["mass_kg"]
        offset = record.get("offset_parent_m",[0.,0.,0.])
        if type(mass) not in (int,float) or not math.isfinite(mass) or mass<0:
            raise ValueError("Each drive mass must be finite and nonnegative")
        if not isinstance(offset,(list,tuple)) or len(offset)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in offset):
            raise ValueError("Expected three finite parent-frame offset components in metres")
        mounts[j.name] = dict(drive=name,parent_link=j.parent,mass_kg=mass,offset_parent_m=list(offset))
    checked = _sample_poses(arm,poses,0)
    gravity = gravity_vector()
    cases = _mount_cases(arm,mounts,checked)
    peaks = {}
    for name in names:
        label = max(cases,key=lambda p:abs(cases[p]["holding_increment_nm"][name]))
        value = cases[label]["holding_increment_nm"][name]
        peaks[name] = dict(pose=label,signed_holding_increment_nm=value,absolute_holding_increment_nm=abs(value))
    result = dict(layout=bom_rows[0]["layout"],**geometry,actual_forearm_length_m=arm.link("forearm").length_m,
                gravity_world_m_s2=gravity.tolist(),mounts=mounts,
                total_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values()),
                fixed_base_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values() if m["parent_link"] is None),
                moving_drive_mass_kg=sum(m["mass_kg"] for m in mounts.values() if m["parent_link"] is not None),
                poses=cases,peak_by_joint=peaks)
    if static_loads is not None:
        result["static_holding"] = _holding_assessment(arm,bom_rows,cases,static_loads,size_static_payload,size_payload_com_axis,direction,payload_com_box_m,payload_com_tolerance_m)
        if "static_holding_path" in static_loads:
            result["static_holding"]["static_holding_path"] = _static_holding_path(arm,bom_rows,mounts,checked,static_loads)
        if check_fixture_flange:
            holding = result["static_holding"]
            holes = holding.get("fixture_block",{}).get("through_holes_x")
            holding["fixture_flange_projection"] = _flange_projection(arm.link("tool_flange").genome.section,holes,hole_position_tolerance_yz_m,hole_diameter_oversize_m,flange_outer_radius_m,flange_inner_radius_m)
        if fastener_fit is not None:
            holding = result["static_holding"]
            block = holding.get("fixture_block",{})
            holding["fastener_fit"] = _fastener_fit(block.get("through_holes_x"),fastener_fit,fixture_block=block)
            if check_plate_footprint:
                holding["fastener_fit"]["plate_footprint"] = _plate_footprint(
                    arm.link("tool_flange").genome.section,holding["fixture_block"],fastener_fit,flange_outer_radius_m)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bom",type=Path)
    parser.add_argument("masses",type=Path)
    parser.add_argument("poses",type=Path)
    parser.add_argument("--static-loads",type=Path,help="Matched-pose arm, housing, tool and workpiece gravity assessment")
    parser.add_argument("--size-static-payload",action="store_true",help="Solve the sampled holding payload range at the same workpiece center")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--size-payload-com-direction",type=float,nargs=3,metavar=("DX","DY","DZ"),help="Solve signed travel from the reference center along this tool-frame direction")
    group.add_argument("--size-payload-com-axis",choices=("x","y","z"),help="Solve the absolute workpiece center coordinate at fixed mass")
    parser.add_argument("--payload-com-box-m",nargs=6,type=float,metavar=("XMIN","YMIN","ZMIN","XMAX","YMAX","ZMAX"),help="Tool-frame fixture box for directional workpiece center sizing")
    parser.add_argument("--payload-com-tolerance-m",nargs=3,type=float,metavar=("TX","TY","TZ"),help="Independent tool-frame CoM placement half widths in metres")
    parser.add_argument("--check-fixture-flange",action="store_true",help="Project fixture bores onto the hollow flange end section")
    parser.add_argument("--hole-position-tolerance-yz-m",nargs=2,type=float,metavar=("TY","TZ"),help="Independent bore center half widths in tool coordinates (m)")
    parser.add_argument("--hole-diameter-oversize-m",type=float,help="Maximum increase in bore diameter (m)")
    parser.add_argument("--flange-outer-radius-m",type=float,help="Outside flange corner radius (m)")
    parser.add_argument("--flange-inner-radius-m",type=float,help="Inside flange corner radius (m)")
    parser.add_argument("--check-plate-footprint",action="store_true",help="Check fixture plate coverage of the rotating flange outer profile")
    parser.add_argument("--fastener-fit",type=Path,help="JSON shank, minimum bores, flange centers and independent plate/flange placement errors")
    args = parser.parse_args(argv)
    try:
        masses = json.loads(args.masses.read_text(encoding="utf-8"),object_pairs_hook=_unique_names)
        load = json.loads(args.static_loads.read_text(encoding="utf-8"),object_pairs_hook=_unique_names) if args.static_loads else None
        fit = json.loads(args.fastener_fit.read_text(encoding="utf-8"),object_pairs_hook=_unique_names) if args.fastener_fit else None
        if args.fastener_fit and not isinstance(fit,dict):
            raise ValueError("Fastener fit file must contain a JSON object")
        result = drive_mount_gravity(read_bom(args.bom),masses,load_waypoints(args.poses),static_loads=load,size_static_payload=args.size_static_payload,size_payload_com_axis=args.size_payload_com_axis,
                                   size_payload_com_direction=args.size_payload_com_direction,payload_com_box_m=args.payload_com_box_m,payload_com_tolerance_m=args.payload_com_tolerance_m,
                                   check_fixture_flange=args.check_fixture_flange,hole_position_tolerance_yz_m=args.hole_position_tolerance_yz_m,hole_diameter_oversize_m=args.hole_diameter_oversize_m,
                                   flange_outer_radius_m=args.flange_outer_radius_m,flange_inner_radius_m=args.flange_inner_radius_m,fastener_fit=fit,check_plate_footprint=args.check_plate_footprint)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (OSError,KeyError,TypeError,ValueError,OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
