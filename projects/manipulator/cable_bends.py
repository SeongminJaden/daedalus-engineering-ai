"""Tool-fixed circular fillets and chord bounds for a uniform cable."""
import math
from fractions import Fraction

import numpy as np


def _arc_point(arc,t):
    angle = t*arc["sweep_rad"]
    tangent = np.array(arc["tangent_start"])
    inward = np.array(arc["inward_start"])
    return np.array(arc["start_m"])+arc["radius_m"]*(math.sin(angle)*tangent+2*math.sin(angle/2)**2*inward)


def rounded_segments(points,radii,density):
    if (not isinstance(radii,(list,tuple)) or len(radii)!=len(points)-2 or
            any(type(r) not in (int,float) or not math.isfinite(r) or r<0 for r in radii)):
        raise ValueError("Supply one finite nonnegative bend radius per interior cable point")
    vertices = np.asarray(points,dtype=float)
    lengths = [math.dist(a,b) for a,b in zip(points,points[1:])]
    if any(not math.isfinite(length) or length<=0 for length in lengths):
        raise ValueError("Rounded cable segments need finite distinct endpoints")
    directions = np.diff(vertices,axis=0)/np.array(lengths)[:,None]
    trims = [0.]*len(points)
    arcs = {}
    for i,r in enumerate(radii,1):
        if r==0:
            continue
        u,v = directions[i-1],directions[i]
        normal = np.cross(u,v)
        sine,cosine = math.hypot(*normal),float(np.dot(u,v))
        if sine<=8*np.finfo(float).eps:
            if cosine<0:
                raise ValueError("A reversal cannot carry a positive tangent bend radius")
            continue
        angle = math.atan2(sine,cosine)
        trim = r*(sine/(1+cosine) if cosine>=0 else (1-cosine)/sine)
        if not math.isfinite(trim) or trim>min(lengths[i-1],lengths[i]):
            raise ValueError("Circular bend exceeds an adjacent cable segment")
        trims[i] = trim
        start = vertices[i]-trim*u
        inward = np.cross(normal/sine,u)
        # The centroid is the integral of the arc position over uniform angle.
        radial_mean = 1-math.sin(angle)/angle if angle>1e-3 else angle**2*(1/6-angle**2/120)
        centroid = start+r*((2*math.sin(angle/2)**2/angle)*u+radial_mean*inward)
        arcs[i] = dict(kind="arc",waypoint_index=i,radius_m=r,sweep_rad=angle,trim_m=trim,start_m=start.tolist(),
                       end_m=(vertices[i]+trim*v).tolist(),tangent_start=u.tolist(),inward_start=inward.tolist(),
                       length_m=r*angle,com_m=centroid.tolist())
    pieces = []
    for i,length in enumerate(lengths):
        available = length-(trims[i]+trims[i+1])
        if available<0:
            raise ValueError("Adjacent cable bends overlap on a shared segment")
        if available>0:
            a = vertices[i]+trims[i]*directions[i]
            b = vertices[i+1]-trims[i+1]*directions[i]
            pieces.append(dict(kind="straight",segment_index=i,start_m=a.tolist(),end_m=b.tolist(),
                               length_m=available,com_m=(a/2+b/2).tolist()))
        if i+1 in arcs:
            pieces.append(arcs[i+1])
    for piece in pieces:
        piece["mass_kg"] = piece["length_m"]*density
        if not math.isfinite(piece["mass_kg"]) or piece["mass_kg"]<=0:
            raise ValueError("Rounded cable mass exceeds the numeric range")
    return pieces


def rounded_box_clearance(route,lo,hi,radius,clearance,segment_distance):
    best_lower,best_upper = math.inf,math.inf
    witness = None
    for index,piece in enumerate(route["segments"]):
        arc = piece["kind"]=="arc"
        count = max(1,math.ceil(piece["sweep_rad"]/(math.pi/32))) if arc else 1
        sagitta = 2*piece["radius_m"]*math.sin(piece["sweep_rad"]/(4*count))**2 if arc else 0.
        scale = max(abs(x) for point in (piece["start_m"],piece["end_m"],lo,hi) for x in point)
        guard = 128*math.ulp(float(max(scale,piece.get("radius_m",0),radius+clearance)))
        for k in range(count):
            a = _arc_point(piece,k/count) if arc else piece["start_m"]
            b = _arc_point(piece,(k+1)/count) if arc else piece["end_m"]
            pts = [[Fraction(str(float(v))) for v in p] for p in (a,b)]
            _,t,p,q = segment_distance(*pts,lo,hi)
            best_lower = min(best_lower,max(0.,math.dist(p,q)-sagitta-guard))
            fraction = (k+float(t))/count
            actual = list(map(float,_arc_point(piece,fraction) if arc else p))
            box = [float(max(left,min(v,right))) for v,left,right in zip(actual,lo,hi)]
            upper = math.dist(actual,box)+guard
            if upper<best_upper:
                best_upper = upper
                witness = dict(piece_index=index,piece_fraction=fraction,centerline_point_m=actual,box_point_m=box)
    target = float(radius+clearance)
    status = "clear" if best_lower>=target else ("violation" if best_upper<target else "inconclusive")
    return dict(**witness,status=status,passes=status=="clear",centerline_distance_lower_m=best_lower,
                centerline_distance_upper_m=best_upper,surface_clearance_lower_m=best_lower-float(radius),
                margin_m=best_lower-target)
