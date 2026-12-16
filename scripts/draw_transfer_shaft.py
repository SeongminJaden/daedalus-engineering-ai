"""Export the selected transfer shaft as a drawing, STEP solid or URDF inertial link."""
import argparse
from dataclasses import dataclass, replace
import math
from pathlib import Path

from projects.manipulator.drive_mount_gravity import _span_displacement
from projects.manipulator.startup_torque import _speed_bound
from scripts.check_transfer_holding import overload_study, redesign_study, robust_fit_study


@dataclass(frozen=True)
class ShaftBlank:
    length_mm: float
    od_mm: float
    bore_mm: float
    od_tolerance_mm: float
    bore_tolerance_mm: float
    density_kg_m3: float
    mass_g: float
    installation_scale: float


def selected_shaft(data):
    study = robust_fit_study(data)
    scenario, = (s for s in study["scenarios"] if s["required_scale"] == 1.25)
    selected = scenario["selected"]
    if selected is None:
        raise ValueError("No shaft qualifies at the requested installation scale")
    stock = redesign_study(data)["baseline_inputs"]
    length = stock["length_m"]*1000
    density = stock["density_kg_m3"]
    od = selected["nominal_od_um"]/1000
    bore = selected["bore_um"]/1000
    od_tol = (max(stock["outer_diameter_limits_m"])-min(stock["outer_diameter_limits_m"]))*500
    bore_tol = (max(stock["inner_diameter_limits_m"])-min(stock["inner_diameter_limits_m"]))*500
    mass = selected["nominal_mass_kg"]*1000
    return ShaftBlank(length,od,bore,od_tol,bore_tol,density,mass,scenario["required_scale"])


def render_shaft(data):
    blank = selected_shaft(data)
    length,od,bore = blank.length_mm,blank.od_mm,blank.bore_mm
    od_tol,bore_tol = blank.od_tolerance_mm,blank.bore_tolerance_mm
    mass,density = blank.mass_g,blank.density_kg_m3
    # Side view spans 600 SVG units. Section A–A is enlarged independently.
    sy,ey = 252,320
    half_od,half_bore = od*300/length,bore*300/length
    outer,inner = 97,97*bore/od
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 720" width="1120" height="720" role="img" aria-labelledby="title desc">
<title id="title">Transfer shaft blank — longitudinal view and transverse section</title>
<desc id="desc">A concentric through-bored blank, nominal length {length:g} mm, outside diameter {od:.3f} mm, bore {bore:.3f} mm. Section A–A shows the annular wall.</desc>
<defs>
 <pattern id="hatch" width="8" height="8" patternUnits="userSpaceOnUse"><path d="M-2 2L2 -2M0 8L8 0M6 10L10 6" fill="none" stroke="#869bad" stroke-width="1"/></pattern>
 <marker id="arrow" orient="auto-start-reverse" viewBox="0 0 10 8" refX="10" refY="4" markerWidth="9" markerHeight="7"><path d="M0 0L10 4 0 8Z" fill="#31566b"/></marker>
 <style>
 text {{ font-family:Arial,Helvetica,sans-serif;fill:#203745 }} .label {{font-size:19px}} .small {{font-size:16px}} .head {{font-size:22px;font-weight:bold}} .line {{fill:none;stroke:#233845;stroke-width:2}} .axis {{fill:none;stroke:#607e8c;stroke-width:1.3;stroke-dasharray:15 4 3 4}} .guide {{fill:none;stroke:#617f8e;stroke-width:1.2}} .dim {{fill:none;stroke:#31566b;stroke-width:1.4;marker-start:url(#arrow);marker-end:url(#arrow)}}
 </style>
</defs>
<rect width="1120" height="720" fill="white"/><rect x="24" y="24" width="1072" height="672" fill="none" stroke="#84959b"/>
<text x="54" y="72" font-size="33" font-weight="bold">Transfer shaft blank</text>
<text x="54" y="104" class="label">105 N transverse load study · {blank.installation_scale:.2f}× installation tolerance</text>
<path d="M24 128H1096" class="guide"/>
<text x="55" y="167" class="head">Longitudinal view</text>
<rect id="side-outline" x="80" y="{sy-half_od:.6f}" width="600" height="{2*half_od:.6f}" class="line"/>
<path d="M80 {sy-half_bore:.6f}H680 M80 {sy+half_bore:.6f}H680" stroke="#506c7c" stroke-width="1.4" stroke-dasharray="8 5"/>
<path d="M58 {sy}H704" class="axis"/>
<path d="M380 209V295" class="axis"/><text x="370" y="200" class="small">A</text><text x="370" y="313" class="small">A</text>
<path d="M80 289V355 M680 289V355" class="guide"/><path d="M80 344H680" class="dim"/>
<rect x="321" y="329" width="118" height="27" fill="white"/><text x="380" y="350" text-anchor="middle" class="label">{length:g} nominal</text>
<text x="746" y="167" class="head">Section A–A</text><text x="746" y="194" class="small">Enlarged</text>
<circle cx="910" cy="{ey}" r="{outer}" fill="url(#hatch)" stroke="#233845" stroke-width="2"/>
<circle id="bore" cx="910" cy="{ey}" r="{inner:.6f}" fill="white" stroke="#233845" stroke-width="2"/>
<path d="M795 {ey}H1025 M910 207V432" class="axis"/>
<path d="M814 277H760L725 251" class="guide"/><circle cx="823" cy="277" r="2.8" fill="#31566b"/><path d="M814 277H823" class="guide"/>
<text x="690" y="235" class="small">OD</text>
<path d="M{910-inner:.6f} {ey}L780 365H720" class="guide"/><circle cx="{910-inner:.6f}" cy="{ey}" r="2.8" fill="#31566b"/><text x="717" y="389" class="small">Through bore</text>
<path d="M24 451H1096 M613 451V615 M24 615H1096" class="guide"/>
<text x="54" y="489" class="head">Dimensions in mm</text>
<text x="54" y="527" class="label">Outside diameter</text><text x="295" y="527" class="label">Ø{od:.3f} ± {od_tol:.3f}</text>
<text x="54" y="565" class="label">Through bore</text><text x="295" y="565" class="label">Ø{bore:.3f} ± {bore_tol:.3f}</text>
<text x="54" y="598" class="small">Length tolerance unspecified.</text>
<text x="642" y="489" class="head">Nominal mass properties</text>
<text x="642" y="527" class="label">Blank mass</text><text x="879" y="527" class="label">{mass:.3f} g</text>
<text x="642" y="565" class="label">Model density</text><text x="879" y="565" class="label">{density:,.0f} kg/m³</text>
<text x="54" y="649" class="small">Ideal smooth annulus. Threads, journals, end details, surface finish and material grade are unspecified.</text>
<text x="54" y="678" class="small">DAEDALUS · Manipulator transfer study</text><text x="1060" y="678" text-anchor="end" class="small">Research drawing · NTS</text>
</svg>
'''


def render_urdf(data):
    """Emit a free-standing inertial link with X along the concentric through bore."""
    blank = selected_shaft(data)
    return _shaft_urdf(blank)


_BOX_PAD_M = 1e-12
_MAX_COLLISION_SECTORS = 4096


def _diametral_errors_um(blank, sectors):
    outer,bore = blank.od_mm/2000,blank.bore_mm/2000
    half = math.pi/sectors
    tangential = outer*math.sin(half)+_BOX_PAD_M
    # Rationalized radius difference avoids cancellation for very fine sectors.
    far = math.hypot(outer+_BOX_PAD_M,tangential)
    outer_growth = (_BOX_PAD_M*(2*outer+_BOX_PAD_M)+tangential**2)/(far+outer)
    bore_loss = 2*bore*math.sin(half/2)**2+_BOX_PAD_M
    return 2e6*outer_growth,2e6*bore_loss


def collision_sector_count(blank, max_error_um):
    if type(max_error_um) not in (int,float) or not math.isfinite(max_error_um) or max_error_um<=0:
        raise ValueError("Maximum diametral error must be finite and positive in µm")
    for sectors in range(4,_MAX_COLLISION_SECTORS+1,4):
        if max(_diametral_errors_um(blank,sectors)) <= max_error_um:
            return sectors
    raise ValueError(f"Requested accuracy exceeds the {_MAX_COLLISION_SECTORS}-box export limit")


def _shaft_urdf(blank, mesh_filename=None, collision_blank=None, sectors=72):
    from xml.etree import ElementTree as ET

    length = blank.length_mm/1000
    outer = blank.od_mm/2000
    inner = blank.bore_mm/2000
    mass = blank.density_kg_m3*math.pi*(outer**2-inner**2)*length
    radial_sum = outer**2+inner**2
    axial = mass*radial_sum/2
    transverse = mass*(3*radial_sum+length**2)/12
    robot = ET.Element("robot",name="transfer_shaft_blank")
    link = ET.SubElement(robot,"link",name="transfer_shaft")
    inertial = ET.SubElement(link,"inertial")
    ET.SubElement(inertial,"origin",xyz=f"{length/2} 0 0",rpy="0 0 0")
    ET.SubElement(inertial,"mass",value=str(mass))
    ET.SubElement(inertial,"inertia",ixx=str(axial),ixy="0",ixz="0",
                  iyy=str(transverse),iyz="0",izz=str(transverse))
    if mesh_filename is not None:
        visual = ET.SubElement(link,"visual")
        geometry = ET.SubElement(visual,"geometry")
        ET.SubElement(geometry,"mesh",filename=mesh_filename)
    if collision_blank is not None:
        outer,inner = collision_blank.od_mm/2000,collision_blank.bore_mm/2000
        if collision_blank != blank:
            link.append(ET.Comment(f" Collision envelope: OD {collision_blank.od_mm:.3f} mm, bore {collision_blank.bore_mm:.3f} mm. Visual and inertia are nominal. "))
        half = math.pi/sectors
        # A wedge has radial projection [inner*cos(half), outer] and tangential
        # projection within ±outer*sin(half). Pad for floating-point transforms.
        guard = _BOX_PAD_M
        low,high = inner*math.cos(half)-guard,outer+guard
        tangent = outer*math.sin(half)+guard
        center = (low+high)/2
        for i in range(sectors):
            theta = i*math.tau/sectors
            box = ET.SubElement(link,"collision",name=f"annulus_{i:02d}")
            ET.SubElement(box,"origin",xyz=f"{length/2} {center*math.cos(theta)} {center*math.sin(theta)}",
                          rpy=f"{theta} 0 0")
            geometry = ET.SubElement(box,"geometry")
            ET.SubElement(geometry,"box",size=f"{collision_blank.length_mm/1000} {high-low} {2*tangent}")
    ET.indent(robot,space="  ")
    return ET.tostring(robot,encoding="unicode",xml_declaration=True)+"\n"


def export_visual_urdf(data, destination):
    """Triangulate four concentric rings with a maximum 10 µm radial chord error."""
    if destination.suffix.lower()!=".urdf":
        raise ValueError("Use a .urdf destination for the visual link")
    blank = selected_shaft(data)
    mesh = destination.with_suffix(".obj")
    mesh.write_text(_visual_obj(blank),encoding="ascii")
    destination.write_text(_shaft_urdf(blank,mesh.name),encoding="utf-8")


def _visual_obj(blank):
    outer,bore = blank.od_mm/2000,blank.bore_mm/2000
    # Rounding the segment count up to a multiple of four preserves the OD extrema.
    sectors = 4*math.ceil(math.pi/(4*math.acos(1-10e-6/outer)))
    lines = ["# Transfer shaft blank. Coordinates in metres, +X from left end.",
             "o transfer_shaft"]
    for x,radius in ((0,outer),(blank.length_mm/1000,outer),(0,bore),(blank.length_mm/1000,bore)):
        for i in range(sectors):
            theta = i*math.tau/sectors
            lines.append(f"v {x:.12f} {radius*math.cos(theta):.12f} {radius*math.sin(theta):.12f}")
    for i in range(sectors):
        j = (i+1)%sectors
        # Outer wall, bore wall, left end annulus and right end annulus.
        for quad in ((i,j,sectors+j,sectors+i),
                     (2*sectors+i,3*sectors+i,3*sectors+j,2*sectors+j),
                     (i,2*sectors+i,2*sectors+j,j),
                     (sectors+i,sectors+j,3*sectors+j,3*sectors+i)):
            a,b,c,d = (k+1 for k in quad)
            lines.extend((f"f {a} {b} {c}",f"f {a} {c} {d}"))
    return "\n".join(lines)+"\n"


def static_bow_bounds(data, blank):
    """Bound centerline displacement and section rotation for the live transfer load case."""
    from projects.manipulator.drive_mount_gravity import _shaft_mass_properties

    study = overload_study(data)
    control = study["selected"]["stock_inputs"]
    spec = dict(control,outer_diameter_m=blank.od_mm/1000,inner_diameter_m=blank.bore_mm/1000,
                outer_diameter_limits_m=[(blank.od_mm+d)/1000 for d in (-blank.od_tolerance_mm,blank.od_tolerance_mm)],
                inner_diameter_limits_m=[(blank.bore_mm+d)/1000 for d in (-blank.bore_tolerance_mm,blank.bore_tolerance_mm)])
    corners = _shaft_mass_properties(spec)["diameter_tolerance"]["corners"]
    length = control["length_m"]
    displacement = slope = 0.
    for row in corners.values():
        bending = row["static_bending"]
        supports = bending["support_stiffness_tolerance"]
        displacement = max(displacement,supports["peak_span_displacement"]["absolute_upper_bound_m"])
        # Settlement chord slope can be adverse even when only one support softens.
        force = abs(study["center_load_n"])
        nominal = control["static_bending"]["supports"]
        kmin = supports["minimum_stiffness_n_m"]
        chord = max(abs(force/(2*left)-force/(2*right)) for left in (nominal["left_stiffness_n_m"],kmin["left"])
                    for right in (nominal["right_stiffness_n_m"],kmin["right"]))
        slope = max(slope,(chord+3*abs(bending["signed_beam_deflection_m"]))/length)
    radius = (blank.od_mm+blank.od_tolerance_mm)/2000
    return dict(load_n=study["center_load_n"],center_displacement_m=displacement,slope_bound=slope,
                section_point_motion_m=2*radius*math.sin(math.atan(slope)/2))


def export_collision_urdf(data, destination, *, max_error_um=None, manufacturing_envelope=False, center_offset_um=0., tilt_deg=0., static_bow=False):
    if destination.suffix.lower()!=".urdf":
        raise ValueError("Use a .urdf destination for the collision link")
    blank = selected_shaft(data)
    envelope = (replace(blank,od_mm=blank.od_mm+blank.od_tolerance_mm,bore_mm=blank.bore_mm-blank.bore_tolerance_mm)
                if manufacturing_envelope else blank)
    if type(center_offset_um) not in (float,int) or not math.isfinite(center_offset_um) or center_offset_um<0:
        raise ValueError("Center offset must be a finite, nonnegative radial distance in µm")
    if type(tilt_deg) not in (float,int) or not math.isfinite(tilt_deg) or not 0<=tilt_deg<90:
        raise ValueError("Midpoint tilt must be a finite angle from zero to less than 90 degrees")
    if tilt_deg:
        tilt = math.radians(tilt_deg)
        sine = math.sin(tilt)
        # Projection of an end cross-section may extend past the nominal end plane.
        envelope = replace(envelope,length_mm=envelope.length_mm+envelope.od_mm*sine,
                           od_mm=envelope.od_mm+envelope.length_mm*sine,
                           bore_mm=envelope.bore_mm*math.cos(tilt)-envelope.length_mm*sine)
    if static_bow:
        bow = static_bow_bounds(data,blank)
        center,rotation = bow["center_displacement_m"],bow["section_point_motion_m"]
        radial_mm = 1000*(center+rotation)
        axial_mm = 1000*(center*math.sin(math.radians(tilt_deg))+rotation)
        envelope = replace(envelope,od_mm=envelope.od_mm+2*radial_mm,bore_mm=envelope.bore_mm-2*radial_mm,
                           length_mm=envelope.length_mm+2*axial_mm)
    if center_offset_um>=envelope.bore_mm*500:
        raise ValueError("Installation allowances consume the entire guaranteed open bore")
    if center_offset_um:
        diameter_change_mm = center_offset_um/500
        envelope = replace(envelope,od_mm=envelope.od_mm+diameter_change_mm,bore_mm=envelope.bore_mm-diameter_change_mm)
    sectors = 72 if max_error_um is None else collision_sector_count(envelope,max_error_um)
    if envelope.bore_mm/2000*math.cos(math.pi/sectors)<=_BOX_PAD_M:
        raise ValueError("Remaining bore is below collision box padding resolution")
    mesh = destination.with_name("transfer-shaft-visual.obj")
    content = _visual_obj(blank)
    if mesh.exists():
        if mesh.read_text(encoding="ascii")!=content:
            raise ValueError("Existing visual OBJ differs from the selected shaft")
    else:
        mesh.write_text(content,encoding="ascii")
    destination.write_text(_shaft_urdf(blank,mesh.name,collision_blank=envelope,sectors=sectors),encoding="utf-8")


def _axial_positioning(low, high, step_mm, uncertainty_mm, stroke_mm=None):
    from fractions import Fraction

    uncertainty = Fraction(str(uncertainty_mm or 0))
    start,end = (Fraction(str(v)) for v in (stroke_mm or (0,0)))
    left,right = low+uncertainty-start,high-uncertainty-end
    result = dict(position_uncertainty_mm=float(uncertainty),step_mm=step_mm,
                  robust_command_interval_mm=[float(left),float(right)] if left<=right else None,
                  zero_command_passes=left<=0<=right,feasible=False)
    if stroke_mm is not None:
        result["stroke_offsets_mm"] = list(stroke_mm)
    if low>high:
        return dict(result,status="pocket_too_short")
    if high-low<2*uncertainty:
        return dict(result,status="uncertainty_exceeds_pocket")
    if left>right:
        return dict(result,status="stroke_exceeds_available_travel")
    middle = (left+right)/2
    command = middle
    if step_mm is not None:
        step = Fraction(str(step_mm))
        first,last = math.ceil(left/step),math.floor(right/step)
        if first>last:
            return dict(result,status="no_grid_position",grid_count=0)
        # On an exact midpoint tie choose the smaller signed index.
        index = min(last,max(first,math.ceil(middle/step-Fraction(1,2))))
        command = index*step
        result.update(first_grid_index=first,last_grid_index=last,grid_count=last-first+1,recommended_index=index)
    if stroke_mm is not None:
        result["actual_translation_range_mm"] = [float(command+start-uncertainty),float(command+end+uncertainty)]
        margins = dict(minimum_stroke_left=command-left,maximum_stroke_right=right-command)
        result["limiting_endpoints"] = [key for key,value in margins.items() if value==min(margins.values())]
    return dict(result,status="feasible",feasible=True,recommended_command_mm=float(command),
                recommended_command_exact_mm=str(command),worst_left_margin_mm=float(command-left),
                worst_right_margin_mm=float(right-command),worst_end_margin_mm=float(min(command-left,right-command)))


def _end_stop_relief(low, high, step_mm, uncertainty_mm, stroke_mm):
    """Minimize nonnegative outward relief on one or both ends at a realizable command."""
    from fractions import Fraction

    error = Fraction(str(uncertainty_mm or 0))
    start,end = (Fraction(str(v)) for v in stroke_mm)
    left,right = low+error-start,high-error-end
    middle = (left+right)/2
    step = Fraction(str(step_mm)) if step_mm is not None else None
    command = middle if step is None else step*math.ceil(middle/step-Fraction(1,2))
    def alternative(position):
        l,r = max(Fraction(0),left-position),max(Fraction(0),position-right)
        return dict(command_mm=float(position),left_outward_mm=float(l),right_outward_mm=float(r),total_mm=float(l+r),
                    exact_mm=dict(command=str(position),left_outward=str(l),right_outward=str(r),total=str(l+r)))
    # Required total relief is flat between the bounds and grows linearly outside.
    # Closest to the midpoint minimizes total, then the larger individual cut.
    split = alternative(command)
    if left<=command<=right:
        return dict(left_only=split,right_only=split,minimum_total=split)
    left_only = step*math.floor(right/step) if step else right
    right_only = step*math.ceil(left/step) if step else left
    return dict(left_only=alternative(left_only),right_only=alternative(right_only),minimum_total=split)


def _floor_sum(n, m, a, b):
    """Sum floor((a*i+b)/m), i=0..n-1, by Euclidean reduction."""
    result = 0
    while True:
        q,a = divmod(a,m)
        result += n*(n-1)*q//2
        q,b = divmod(b,m)
        result += n*q
        y = a*n+b
        if y<m:
            return result
        n,b = divmod(y,m)
        m,a = a,m


def _quantized_relief(low,high,command_step,error,stroke,increment,caps):
    from fractions import Fraction

    q = Fraction(str(increment))
    g = Fraction(str(command_step)) if command_step else None
    e = Fraction(str(error or 0))
    left = low+e-Fraction(str(stroke[0]))
    right = high-e-Fraction(str(stroke[1]))
    # Each single-ended repair bounds the useful count on that end.
    rightmost = g*math.floor(right/g) if g else right
    leftmost = g*math.ceil(left/g) if g else left
    maxima = [max(0,math.ceil((left-rightmost)/q)),max(0,math.ceil((leftmost-right)/q))]
    for i,cap in enumerate(caps):
        if cap is not None:
            maxima[i] = min(maxima[i],Fraction(str(cap))//q)
    if g:
        unit = math.lcm(*(v.denominator for v in (q,g,left,right)))
        pitch,travel,L,R = (int(v*unit) for v in (q,g,left,right))
    def first_left_count(total):
        first,last = max(0,total-maxima[1]),min(total,maxima[0])
        if first>last or left>right+total*q:
            return None
        if not g:
            return first
        # For j left cuts, admissible command indices lie in
        # [ceil((L-j*pitch)/travel), floor((R+(total-j)*pitch)/travel)].
        def count_through(end):
            n = end-first+1
            return (n+_floor_sum(n,travel,-pitch,R+(total-first)*pitch)
                    +_floor_sum(n,travel,pitch,first*pitch-L))
        if count_through(last)==0:
            return None
        a,b = first,last
        while a<b:
            mid = (a+b)//2
            if count_through(mid):
                b = mid
            else:
                a = mid+1
        return a
    lo,hi = 0,sum(maxima)
    if first_left_count(hi) is None:
        return dict(status="no_capped_solution",feasible=False)
    while lo<hi:
        mid = (lo+hi)//2
        if first_left_count(mid) is None:
            lo = mid+1
        else:
            hi = mid
    j = first_left_count(lo)
    l,r = j*q,(lo-j)*q
    x = g*math.ceil((left-l)/g) if g else (left-l+right+r)/2
    return dict(status="feasible",feasible=True,command_mm=float(x),left_outward_mm=float(l),
                right_outward_mm=float(r),total_mm=float(l+r),left_steps=j,right_steps=lo-j,
                exact_mm=dict(command=str(x),left_outward=str(l),right_outward=str(r),total=str(l+r)))


def _toleranced_relief(low,high,command_step,error,stroke,increment,caps,cut_errors):
    """Separate uncut ends (zero error) from positive grid cuts with bounded error."""
    from fractions import Fraction
    from itertools import product

    q = Fraction(str(increment))
    tolerances = [Fraction(str(v or 0)) for v in cut_errors]
    options = []
    for active in product((False,True),repeat=2):
        u = [t if on else Fraction(0) for t,on in zip(tolerances,active)]
        # A positive cut no larger than its uncertainty guarantees no relief;
        # leaving that end untouched always costs less.
        initial = [(t//q+1)*q if on else Fraction(0) for t,on in zip(u,active)]
        room = [(None if cap is None else Fraction(str(cap))-cut-t) if on else Fraction(0)
                for cap,cut,t,on in zip(caps,initial,u,active)]
        if any(v is not None and v<0 for v in room):
            continue
        out = _quantized_relief(low-initial[0]+u[0],high+initial[1]-u[1],command_step,error,stroke,increment,room)
        if not out["feasible"]:
            continue
        left = initial[0]+out["left_steps"]*q
        right = initial[1]+out["right_steps"]*q
        command = Fraction(out["exact_mm"]["command"])
        options.append((left+right,left,command,right,u))
    if not options:
        return dict(status="no_capped_solution",feasible=False)
    total,left,command,right,u = min(options,key=lambda row:row[:3])
    return dict(status="feasible",feasible=True,command_mm=float(command),left_outward_mm=float(left),
                right_outward_mm=float(right),total_mm=float(total),left_steps=int(left/q),right_steps=int(right/q),
                actual_left_range_mm=[float(left-u[0]),float(left+u[0])],
                actual_right_range_mm=[float(right-u[1]),float(right+u[1])],
                exact_mm=dict(command=str(command),left_outward=str(left),right_outward=str(right),total=str(total)))


def _last_passing_float(passes, exclusive_end):
    """Find adjacent binary64 values bracketing a monotone nonnegative threshold."""
    import struct

    def value(bits):
        return struct.unpack(">d",bits.to_bytes(8,"big"))[0]

    low,high = 0,int.from_bytes(struct.pack(">d",exclusive_end),"big")
    while high-low>1:
        mid = (low+high)//2
        if passes(value(mid)):
            low = mid
        else:
            high = mid
    return value(low),value(high)


def _largest_passing_tilt(margin):
    zero_margin = margin(0.)
    result = dict(zero_tilt_passes=zero_margin>=0,zero_tilt_margin_mm=float(zero_margin),
                  maximum_supported_deg=None,next_failing_deg=None)
    if zero_margin<0:
        return result
    low,high = _last_passing_float(lambda angle: margin(angle)>=0,90.)
    result.update(maximum_supported_deg=low,threshold_margin_mm=float(margin(low)))
    if high<90.:
        result.update(next_failing_deg=high,next_margin_mm=float(margin(high)))
    return result


def _pivot_window_interval(window, best, margin):
    """Return inward-rounded ends of a passing interval on the binary64 grid."""
    from fractions import Fraction
    import struct

    mask = (1<<64)-1
    sign = 1<<63
    def key(x):
        bits = int.from_bytes(struct.pack(">d",x),"big")
        return bits^mask if bits&sign else bits^sign
    def coordinate(k):
        bits = k^sign if k&sign else k^mask
        return struct.unpack(">d",bits.to_bytes(8,"big"))[0]
    def evaluate(x):
        return margin(Fraction(str(x)))

    peak = evaluate(best)
    if peak<0:
        return dict(feasible=False,interval_mm=None,best_margin_mm=float(peak))
    endpoints = []
    for end in window:
        end = float(end)
        if evaluate(end)<0:
            bad,good = key(end),key(best)
            while abs(good-bad)>1:
                mid = (bad+good)//2
                if evaluate(coordinate(mid))>=0:
                    good = mid
                else:
                    bad = mid
            end = coordinate(good)
        endpoints.append(end)
    return dict(feasible=True,interval_mm=endpoints,best_margin_mm=float(peak))


def _bracket_gaps(left_edge,right_edge,window_left,window_right,keepouts):
    from fractions import Fraction

    gaps = {"window_left":left_edge-window_left,"window_right":window_right-right_edge}
    for i,(left,right) in enumerate(keepouts or ()):
        gaps[f"keepout_{i}"] = max(Fraction(str(left))-right_edge,left_edge-Fraction(str(right)))
    return gaps


def _shop_gap_verification(x,tolerance,window,overhangs,keepouts,required,keepout_tolerances=None,origin_error=None):
    """A passing bracket stays on one side of every keep-out throughout its travel."""
    from fractions import Fraction

    left,right = (Fraction(str(v)) for v in window)
    a,b = (Fraction(str(v)) for v in (overhangs or (0,0)))
    t = Fraction(str(tolerance))
    reserve = Fraction(str(required or 0))
    observations = []
    for error in sorted({-t,t}):
        pivot = x+error
        gaps = _bracket_gaps(pivot-a,pivot+b,left,right,keepouts)
        observations.append((error,pivot,gaps))
    least = min(min(gaps.values()) for _,_,gaps in observations)
    witnesses = [dict(boundary=key,location_error_mm=float(error),actual_pivot_x_mm=float(pivot),
                      bracket_extent_mm=[float(pivot-a),float(pivot+b)])
                 for error,pivot,gaps in observations for key,gap in gaps.items() if gap==least]
    if origin_error is not None:
        datum = Fraction(str(origin_error))
        for w in witnesses:
            direction = -1 if w["location_error_mm"]<0 else 1
            w.update(grid_origin_shift_mm=float(direction*datum),shop_installation_error_mm=float(direction*(t-datum)))
    if keepout_tolerances is not None:
        for w in witnesses:
            if w["boundary"].startswith("keepout_"):
                i = int(w["boundary"].removeprefix("keepout_"))
                lo,hi = keepouts[i]
                error = Fraction(str(keepout_tolerances[i]))
                if x+Fraction(str(w["location_error_mm"]))<lo:
                    shift = -error
                else:
                    shift = error
                w.update(keepout_location_error_mm=float(shift),
                         actual_keepout_extent_mm=[float(lo+error+shift),float(hi-error+shift)])
    return dict(minimum_gap_mm=float(least),required_service_clearance_mm=float(reserve),
                remaining_margin_mm=float(least-reserve),witnesses=witnesses)


def _swept_channels(channels,tolerances):
    from fractions import Fraction
    import sys

    swept = []
    for (lo,hi),tol in zip(channels,tolerances,strict=True):
        error = Fraction(str(tol))
        swept.append((Fraction(str(lo))-error,Fraction(str(hi))+error))
    if any(abs(v)>Fraction(sys.float_info.max) for pair in swept for v in pair):
        raise ValueError("Toleranced keep-out coordinates exceed the representable range")
    return swept


def _aligned_margin_sizing(place,alignment,shop,swept,required,headroom):
    """At each clearance try the grid location giving the best angular headroom."""
    from fractions import Fraction

    base = Fraction(str(required or 0))
    def trial(extra):
        grid = place(shop,lambda length: None,channels=swept,clearance=base+Fraction(str(extra)))["grid"]
        if not grid["count"]:
            return None
        x = Fraction(grid["recommended_x_exact_mm"])
        verified = alignment(x,shop)
        if not _meets_angular_headroom(verified,headroom):
            return None
        return dict(recommended_index=grid["recommended_index"],recommended_x_mm=float(x),
                    recommended_x_exact_mm=str(x),angular_alignment=verified)
    if trial(0.) is None:
        return dict(feasible=False,maximum_extra_margin_mm=None)
    limit,nxt = _last_passing_float(lambda extra: trial(extra) is not None,math.inf)
    optimum = trial(limit)
    optimum.update(feasible=True,maximum_extra_margin_mm=limit,
                   next_extra_mm=nxt if math.isfinite(nxt) else None,
                   next_passes=trial(nxt) is not None if math.isfinite(nxt) else None)
    return optimum


def _mount_origin_allowance(x,shop,window,overhangs,swept,clearance,alignment,headroom):
    """Translate the selected mounting index continuously within its original free span."""
    from fractions import Fraction

    wl,wr = (Fraction(str(v)) for v in window)
    a,b = (Fraction(str(v)) for v in (overhangs or (0,0)))
    t = Fraction(str(shop))
    left,right = x-a-t,x+b+t
    # Keep the bracket on its original side of every channel, including at zero reserve.
    def blockers(shift):
        margins = {"window_left":left+shift-wl,"window_right":wr-right-shift}
        failed = [name for name,value in margins.items() if value<clearance]
        for i,(lo,hi) in enumerate(swept):
            gap = lo-right-shift if right<lo else left+shift-hi
            if gap<=0 or gap<clearance:
                failed.append(f"keepout_{i}")
        if not failed:
            bounds = alignment(x+shift,shop)["interfaces"]
            failed.extend(side for side,v in bounds.items() if
                          Fraction(v["maximum_supported_deg"])-Fraction(v["required_deg"])<Fraction(headroom))
        return failed
    sides = {}
    for label,sign in (("negative",-1),("positive",1)):
        def failures(value):
            return blockers(sign*Fraction(str(value)))
        limit,nxt = _last_passing_float(lambda value: not failures(value),math.inf)
        sides[label] = dict(maximum_shift_magnitude_mm=limit,next_magnitude_mm=nxt if math.isfinite(nxt) else None,
                            next_blockers=failures(nxt) if math.isfinite(nxt) else [])
    return dict(sides=sides,maximum_symmetric_error_mm=min(v["maximum_shift_magnitude_mm"] for v in sides.values()))


def _meets_angular_headroom(alignment,headroom):
    from fractions import Fraction

    return all(Fraction(v["maximum_supported_deg"])-Fraction(v["required_deg"])>=Fraction(headroom)
               for v in alignment["interfaces"].values())


def _trial_shop_datum(shop,datum,place,swept,required,alignment,headroom):
    from fractions import Fraction

    total = Fraction(str(shop))+Fraction(str(datum))
    grid = place(total,lambda length: None,channels=swept,clearance=required)["grid"]
    if not grid["count"]:
        return "no_mount_meets_gap",None
    x = Fraction(grid["recommended_x_exact_mm"])
    angular = alignment(x,total)
    if not _meets_angular_headroom(angular,headroom):
        return "insufficient_angular_headroom",None
    return "feasible",dict(recommended_x_mm=float(x),recommended_x_exact_mm=str(x),
                           recommended_index=grid["recommended_index"],angular_alignment=angular)


def _size_shop_datum(shop,place,swept,required,alignment,headroom):
    """Maximum total grid datum half-width, independent of the quoted shop half-width."""
    def trial(datum):
        return _trial_shop_datum(shop,datum,place,swept,required,alignment,headroom)
    status,_ = trial(0.)
    if status!="feasible":
        return dict(feasible=False,maximum_total_datum_tolerance_mm=None,zero_datum_status=status)
    limit,nxt = _last_passing_float(lambda d: trial(d)[0]=="feasible",math.inf)
    _,best = trial(limit)
    best.update(feasible=True,maximum_total_datum_tolerance_mm=limit,
                next_tolerance_mm=nxt if math.isfinite(nxt) else None,
                next_status=trial(nxt)[0] if math.isfinite(nxt) else None)
    return best


def _datum_frontier(rows,field="grid_origin_sizing",dimension="maximum_total_datum_tolerance_mm"):
    """Sweep the rectangular catalog from looser channel and shop tolerances."""
    from itertools import groupby

    ordered = sorted(rows,key=lambda row:(row["common_channel_tolerance_mm"],row["shop_tolerance_mm"]),reverse=True)
    prior_by_shop = {}
    frontier = []
    for _,group in groupby(ordered,key=lambda row:row["common_channel_tolerance_mm"]):
        suffix_max = -1.
        for row in group:
            shop = row["shop_tolerance_mm"]
            suffix_max = max(suffix_max,prior_by_shop.get(shop,-1.))
            sizing = row[field]
            if sizing["feasible"]:
                datum = sizing[dimension]
                if datum>suffix_max:
                    point = dict(shop_tolerance_mm=shop,common_channel_tolerance_mm=row["common_channel_tolerance_mm"],
                                 recommended_x_mm=sizing["recommended_x_mm"],recommended_index=sizing["recommended_index"])
                    point[dimension] = datum
                    if field=="shop_datum_grade":
                        point["service_gap_verification"] = sizing["service_gap_verification"]
                        point["angular_alignment"] = sizing["angular_alignment"]
                    frontier.append(point)
                prior_by_shop[shop] = max(prior_by_shop.get(shop,-1.),datum)
                suffix_max = max(suffix_max,datum)
    return frontier


def _axis_drift_reserve_mm(lever,maximum,target):
    """Signed change in axis position at the same axial station for two tilt magnitudes."""
    if target>=90:
        return None
    # tan(maximum)-tan(target), evaluated without subtracting nearly equal tangents.
    return (float(lever)*math.sin(math.radians(float(maximum-target)))/
            (math.cos(math.radians(float(maximum)))*math.cos(math.radians(float(target)))))


def _assess_offered_grade(shop,grade,place,swept,required,alignment,headroom,window,overhangs,channel_errors,reserve):
    from fractions import Fraction

    total = Fraction(str(shop))+Fraction(str(grade))
    replay = place(total,lambda length: None,service_sizing=True,channels=swept,clearance=required)
    grid = replay["grid"]
    meets_gap = bool(grid["count"])
    site = grid if meets_gap else replay["service_clearance_sizing"]
    result = dict(feasible=False,datum_grade_mm=grade,status="no_mount_meets_gap")
    if reserve is not None:
        result["margin_above_reserved_datum_mm"] = float(Fraction(str(grade))-Fraction(str(reserve)))
    if not meets_gap and not site["feasible"]:
        result["placement_status"] = replay["status"]
        return result
    x = Fraction(site["recommended_x_exact_mm"])
    angular = alignment(x,total)
    passes = meets_gap and _meets_angular_headroom(angular,headroom)
    status = "feasible" if passes else ("insufficient_angular_headroom" if meets_gap else "no_mount_meets_gap")
    result.update(feasible=passes,status=status,recommended_x_mm=float(x),recommended_x_exact_mm=str(x),
                  recommended_index=site["recommended_index"],angular_alignment=angular)
    result["service_gap_verification"] = _shop_gap_verification(x,total,window,overhangs,swept,required,channel_errors,grade)
    result["angular_margin_after_requirement_deg"] = {
        side:float(Fraction(v["maximum_supported_deg"])-Fraction(v["required_deg"])-Fraction(headroom))
        for side,v in angular["interfaces"].items()}
    lever = Fraction(angular["worst_lever_exact_mm"])
    result["axis_drift_reserve_mm"] = {side:_axis_drift_reserve_mm(lever,Fraction(v["maximum_supported_deg"]),
                                           Fraction(v["required_deg"])+Fraction(headroom))
                                      for side,v in angular["interfaces"].items()}
    # The worst axial lever occurs at an endpoint of the combined error interval.
    ends = [(sign,Fraction(alignment(x+sign*total,0)["worst_lever_exact_mm"])) for sign in ((-1,1) if total else (0,))]
    longest = max(length for _,length in ends)
    result["worst_lever_shifts"] = [dict(shop_shift_exact_mm=str(sign*Fraction(str(shop))),
        datum_shift_exact_mm=str(sign*Fraction(str(grade))),actual_pivot_x_exact_mm=str(x+sign*total))
        for sign,length in ends if length==longest]
    return result


def _label_relaxation_margins(options):
    """Compare service and worst-interface angular residuals among equal-cost repairs."""
    points = []
    for option in options:
        evidence = option["verified_grade"]
        linear = evidence["service_gap_verification"]["remaining_margin_mm"]
        angles = evidence["angular_margin_after_requirement_deg"]
        angle = min(angles.values())
        points.append((linear,angle))
        option["performance_margins"] = dict(service_mm=linear,worst_angular_deg=angle,
                                             limiting_interfaces=[k for k,v in angles.items() if v==angle])
    for option,(linear,angle) in zip(options,points,strict=True):
        option["performance_margins"]["nondominated"] = not any(
            a>=linear and b>=angle and (a>linear or b>angle) for a,b in points)


def _grade_alternatives(rows,verify,reserve,revision_caps=None):
    from collections import defaultdict
    from fractions import Fraction
    from itertools import chain

    by_shop,by_channel = defaultdict(list),defaultdict(list)
    for row in rows:
        by_shop[row["shop_tolerance_mm"]].append(row)
        by_channel[row["common_channel_tolerance_mm"]].append(row)
    for row in rows:
        rejected = row.get("first_rejected_datum_grade")
        if rejected is None:
            continue
        for key in ("recovery_objectives","nearest_joint_changes","joint_recovery_status","with_tightening_caps"):
            rejected.pop(key,None)
        s,c = row["shop_tolerance_mm"],row["common_channel_tolerance_mm"]
        singles = chain(by_shop[s],by_channel[c])
        _compare_revisions(row,rejected,rows,singles,verify,reserve)
        if revision_caps is not None:
            ds,dc = (Fraction(str(v)) for v in revision_caps)
            lo_s,lo_c = Fraction(str(s))-ds,Fraction(str(c))-dc
            permitted = [alt for alt in rows if lo_s<=Fraction(str(alt["shop_tolerance_mm"]))<=Fraction(str(s))
                         and lo_c<=Fraction(str(alt["common_channel_tolerance_mm"]))<=Fraction(str(c))]
            capped = dict(datum_grade_mm=rejected["datum_grade_mm"],bracket_cap_mm=revision_caps[0],channel_cap_mm=revision_caps[1])
            _compare_revisions(row,capped,permitted,permitted,verify,reserve)
            capped["feasible"] = "recovery_objectives" in capped
            if not capped["feasible"]:
                relief = dict(feasible=False,minimum_total_increase_mm=None,options=[])
                capped["cap_relaxation"] = relief
                if "recovery_objectives" in rejected:
                    best,picks = None,[]
                    grade = rejected["datum_grade_mm"]
                    for alt in rows:
                        other_s,other_c = alt["shop_tolerance_mm"],alt["common_channel_tolerance_mm"]
                        if other_s>s or other_c>c or (other_s,other_c)==(s,c):
                            continue
                        cap = alt["grid_origin_sizing"]
                        if not cap["feasible"] or cap["maximum_total_datum_tolerance_mm"]<grade:
                            continue
                        excess_s = max(0,lo_s-Fraction(str(other_s)))
                        excess_c = max(0,lo_c-Fraction(str(other_c)))
                        cost = excess_s+excess_c
                        if best is None or cost<best:
                            best,picks = cost,[]
                        if cost==best:
                            picks.append((other_s,other_c,excess_s,excess_c))
                    def upper_cap(value):
                        cap = float(value)
                        return math.nextafter(cap,math.inf) if Fraction(str(cap))<value else cap
                    for other_s,other_c,incr_s,incr_c in picks:
                        evidence = verify(other_s,other_c,grade)
                        if not evidence["feasible"]:
                            raise ArithmeticError("Relaxed revision caps failed forward verification")
                        relief["options"].append(dict(shop_tolerance_mm=other_s,common_channel_tolerance_mm=other_c,
                            bracket_cap_increase_mm=float(incr_s),channel_cap_increase_mm=float(incr_c),
                            revised_bracket_cap_mm=upper_cap(ds+incr_s),revised_channel_cap_mm=upper_cap(dc+incr_c),verified_grade=evidence))
                    if picks:
                        _label_relaxation_margins(relief["options"])
                        relief.update(feasible=True,minimum_total_increase_mm=float(best),minimum_total_increase_exact_mm=str(best))
            rejected["with_tightening_caps"] = capped


def _compare_revisions(row,rejected,rows,single_candidates,verify,reserve):
    from fractions import Fraction

    def decimal(v):
        return Fraction(str(v))

    grade = rejected["datum_grade_mm"]
    choices = []
    shop,channel = row["shop_tolerance_mm"],row["common_channel_tolerance_mm"]
    if reserve is None or grade>=reserve:
        for alt in single_candidates:
            other_shop,other_channel = alt["shop_tolerance_mm"],alt["common_channel_tolerance_mm"]
            if shop==other_shop and other_channel<channel:
                axis,cost = "channel",decimal(channel)-decimal(other_channel)
            elif channel==other_channel and other_shop<shop:
                axis,cost = "bracket",decimal(shop)-decimal(other_shop)
            else:
                continue
            cap = alt["grid_origin_sizing"]
            if cap["feasible"] and grade<=cap["maximum_total_datum_tolerance_mm"]:
                choices.append((cost,axis,other_shop,other_channel))
    best = min((item[0] for item in choices),default=None)
    alternatives = []
    for cost,axis,s,c in choices:
        if cost==best:
            evidence = verify(s,c,grade)
            if not evidence["feasible"]:
                raise ArithmeticError("Alternative for rejected grade failed forward verification")
            alternatives.append(dict(changed_tolerance=axis,tightening_mm=float(cost),shop_tolerance_mm=s,
                                     common_channel_tolerance_mm=c,verified_grade=evidence))
    rejected["nearest_single_changes"] = alternatives
    if reserve is not None and grade<reserve:
        rejected["recovery_status"] = "grade_below_requested_datum_reserve"
    else:
        rejected["recovery_status"] = "feasible" if alternatives else "no_single_offered_change"
    if rejected["recovery_status"]!="grade_below_requested_datum_reserve":
        best_cost = None
        best_peak = best
        pairs = []
        for alt in rows:
            s,c = alt["shop_tolerance_mm"],alt["common_channel_tolerance_mm"]
            cap = alt["grid_origin_sizing"]
            if s>=shop or c>=channel or not cap["feasible"] or cap["maximum_total_datum_tolerance_mm"]<grade:
                continue
            ds,dc = decimal(shop)-decimal(s),decimal(channel)-decimal(c)
            cost = ds+dc
            best_cost = cost if best_cost is None else min(cost,best_cost)
            peak = max(ds,dc)
            best_peak = peak if best_peak is None else min(peak,best_peak)
            pairs.append((s,c,ds,dc))
        joint = []
        peak_options = list(alternatives) if best_peak==best else []
        for s,c,ds,dc in pairs:
            wins_sum = ds+dc==best_cost and (best is None or best_cost<=best)
            wins_peak = max(ds,dc)==best_peak
            if not (wins_sum or wins_peak):
                continue
            evidence = verify(s,c,grade)
            if not evidence["feasible"]:
                raise ArithmeticError("Joint tolerance change failed forward verification")
            option = dict(shop_tolerance_mm=s,common_channel_tolerance_mm=c,shop_tightening_mm=float(ds),
                          channel_tightening_mm=float(dc),total_tightening_mm=float(ds+dc),verified_grade=evidence)
            if wins_sum:
                joint.append(option)
            if wins_peak:
                peak_options.append(option)
        if not alternatives:
            rejected["nearest_joint_changes"] = joint
            rejected["joint_recovery_status"] = "feasible" if joint else "no_joint_offered_change"
        fewest = alternatives or joint
        costs = [c for c in (best,best_cost) if c is not None]
        if costs:
            minimum = min(costs)
            min_options = (alternatives if best==minimum else [])+(joint if best_cost==minimum else [])
            fewest_cost = best if alternatives else best_cost
            def compact(option):
                return dict(shop_tolerance_mm=option["shop_tolerance_mm"],
                            common_channel_tolerance_mm=option["common_channel_tolerance_mm"],
                            drawing_edits=1 if "changed_tolerance" in option else 2,
                            verified_grade=option["verified_grade"])
            rejected["recovery_objectives"] = dict(fewest_edits=1 if alternatives else 2,
                fewest_edit_total_tightening_mm=float(fewest_cost),fewest_edit_options=list(map(compact,fewest)),
                minimum_total_tightening_mm=float(minimum),minimum_total_options=list(map(compact,min_options)),
                tightening_saved_mm=float(fewest_cost-minimum),minimum_largest_tightening_mm=float(best_peak),
                minimum_largest_options=list(map(compact,peak_options)))


def _shop_tolerance_pairs(shop_options,channel_options,channels,place,window,overhangs,required,alignment,size_margin=False,angular_headroom=None,origin_tolerance=None,size_datum=False,datum_grades=None,revision_caps=None):
    from fractions import Fraction

    candidates,frontier = [],[]
    best_shop = -1
    angular_frontier = []
    previous_angular_shop = -1
    for channel in sorted(set(channel_options),reverse=True):
        channel_errors = [channel]*len(channels)
        swept = _swept_channels(channels,channel_errors)
        best = angular_best = None
        for shop_option in sorted(set(shop_options)):
            shop = Fraction(str(shop_option))+Fraction(str(origin_tolerance or 0))
            if origin_tolerance is not None:
                import sys
                if shop>Fraction(sys.float_info.max):
                    raise ValueError("Combined shop and grid origin error exceeds the representable range")
            replay = place(shop,lambda length: None,service_sizing=size_margin,channels=swept,clearance=required)
            grid = replay["grid"]
            row = dict(shop_tolerance_mm=shop_option,common_channel_tolerance_mm=channel,status=replay["status"],
                       available_count=grid["count"],recommended_x_mm=grid.get("recommended_x_mm"))
            if origin_tolerance is not None:
                row.update(grid_origin_tolerance_mm=origin_tolerance,total_pivot_error_mm=float(shop))
            if size_datum or datum_grades is not None:
                datum = _size_shop_datum(shop_option,place,swept,required,alignment,angular_headroom or 0.)
                row["grid_origin_sizing"] = datum
                if datum["feasible"]:
                    cap = datum["maximum_total_datum_tolerance_mm"]
                    total = Fraction(str(shop_option))+Fraction(str(cap))
                    datum["service_gap_verification"] = _shop_gap_verification(
                        Fraction(datum["recommended_x_exact_mm"]),total,window,overhangs,swept,required,channel_errors,cap)
                if datum_grades is not None:
                    offered = [v for v in datum_grades if datum["feasible"] and v<=datum["maximum_total_datum_tolerance_mm"]]
                    row["shop_datum_grade"] = dict(feasible=False,status="no_offered_grade")
                    def assess(grade):
                        return _assess_offered_grade(shop_option,grade,place,swept,required,alignment,angular_headroom or 0.,
                                                     window,overhangs,channel_errors,origin_tolerance)
                    if offered:
                        selection = assess(max(offered))
                        if not selection["feasible"]:
                            raise ArithmeticError("Selected datum grade failed forward verification")
                        row["shop_datum_grade"] = selection
                    rejected = set(datum_grades)-set(offered)
                    if rejected:
                        row["first_rejected_datum_grade"] = assess(min(rejected))
            if size_margin:
                maximum = replay["service_clearance_sizing"]
                sizing = dict(feasible=False,maximum_extra_margin_mm=None)
                row["additional_margin_sizing"] = sizing
                if maximum["feasible"]:
                    gap = Fraction(maximum["maximum_service_clearance_exact_mm"])
                    base = Fraction(str(required or 0))
                    extra = gap-base
                    sizing.update(maximum_gap_mm=float(gap),governing_x_mm=maximum["recommended_x_mm"],
                                  governing_index=maximum["recommended_index"],limiting_boundaries=maximum["limiting_boundaries"],
                                  base_shortfall_mm=float(max(0,-extra)))
                    if extra>=0:
                        sizing["angular_alignment"] = alignment(Fraction(maximum["recommended_x_exact_mm"]),shop)
                        limit = float(extra)
                        if Fraction(str(limit))>extra:
                            limit = math.nextafter(limit,0.)
                        nxt = math.nextafter(limit,math.inf)
                        def replay_extra(value):
                            return place(shop,lambda length: None,channels=swept,clearance=base+Fraction(str(value)))["grid"]["count"]
                        sizing.update(feasible=True,maximum_extra_margin_mm=limit,maximum_extra_exact_mm=str(extra),
                                      replay_count=replay_extra(limit),next_extra_mm=nxt if math.isfinite(nxt) else None,
                                      next_count=replay_extra(nxt) if math.isfinite(nxt) else None)
                if angular_headroom is not None:
                    constrained = _aligned_margin_sizing(place,alignment,shop,swept,required,angular_headroom)
                    if constrained["feasible"]:
                        constrained["service_gap_verification"] = _shop_gap_verification(
                            Fraction(constrained["recommended_x_exact_mm"]),shop,window,overhangs,swept,required,channel_errors,origin_tolerance)
                        constrained["grid_origin_allowance"] = _mount_origin_allowance(
                            Fraction(constrained["recommended_x_exact_mm"]),shop,window,overhangs,swept,
                            Fraction(str(required or 0))+Fraction(str(constrained["maximum_extra_margin_mm"])),
                            alignment,angular_headroom)
                    sizing["with_angular_headroom"] = constrained
            candidates.append(row)
            if grid["count"]:
                coordinate = Fraction(grid["recommended_x_exact_mm"])
                row["angular_alignment"] = alignment(coordinate,shop)
                row["service_gap_verification"] = _shop_gap_verification(coordinate,
                    shop,window,overhangs,swept,required,channel_errors,origin_tolerance)
                if angular_headroom is not None:
                    # The selected grid point minimizes worst lever among all service-feasible
                    # positions. Both angular limits decrease monotonically with that lever.
                    row["meets_angular_headroom"] = _meets_angular_headroom(row["angular_alignment"],angular_headroom)
                    if row["meets_angular_headroom"]:
                        angular_best = row
                best = row
        # At smaller channel allowance, a row must improve on all previous shop allowances.
        if best is not None and best["shop_tolerance_mm"]>best_shop:
            frontier.append(best)
            best_shop = best["shop_tolerance_mm"]
        if angular_best is not None and angular_best["shop_tolerance_mm"]>previous_angular_shop:
            angular_frontier.append(angular_best)
            previous_angular_shop = angular_best["shop_tolerance_mm"]
    if datum_grades is not None:
        from functools import lru_cache
        @lru_cache(maxsize=None)
        def verify(shop,channel,grade):
            errors = [channel]*len(channels)
            return _assess_offered_grade(shop,grade,place,_swept_channels(channels,errors),required,alignment,
                                         angular_headroom or 0.,window,overhangs,errors,origin_tolerance)
        _grade_alternatives(candidates,verify,origin_tolerance,revision_caps)
    result = dict(candidates=candidates,frontier=frontier)
    if angular_headroom is not None:
        result["with_angular_headroom"] = dict(required_additional_deg=angular_headroom,frontier=angular_frontier)
    if datum_grades is not None:
        result["offered_datum_grades_mm"] = sorted(set(datum_grades))
        result["datum_grade_frontier"] = _datum_frontier(candidates,"shop_datum_grade","datum_grade_mm")
        if origin_tolerance is not None:
            # A point dominated before filtering cannot become optimal: its
            # dominator supports at least as large a verified datum grade.
            qualified = [point for point in result["datum_grade_frontier"] if point["datum_grade_mm"]>=origin_tolerance]
            result["with_reserved_datum"] = dict(required_half_width_mm=origin_tolerance,
                                                 feasible=bool(qualified),datum_grade_frontier=qualified)
    if size_datum or datum_grades is not None:
        result["datum_frontier"] = _datum_frontier(candidates)
    return result


def _shop_channel_sizing(x,tolerance,window,overhangs,channels,required):
    """Hold the selected bracket fixed and replay each independent swept channel."""
    from fractions import Fraction

    a,b = (Fraction(str(v)) for v in (overhangs or (0,0)))
    t = Fraction(str(tolerance))
    left,right = x-a-t,x+b+t
    wl,wr = (Fraction(str(v)) for v in window)
    reserve = Fraction(str(required or 0))
    result = []
    for idx,(lo,hi) in enumerate(channels):
        lo,hi = Fraction(str(lo)),Fraction(str(hi))
        on_right = lo>right
        def gap(error):
            delta = Fraction(str(error))
            return _bracket_gaps(left,right,wl,wr,[(lo-delta,hi+delta)])["keepout_0"]
        def passes(error):
            available = gap(error)
            return available>=reserve and available>0
        bound,nxt = _last_passing_float(passes,math.inf)
        result.append(dict(boundary=f"keepout_{idx}",maximum_symmetric_error_mm=bound,
            limiting_channel_edge="left" if on_right else "right",
            worst_channel_shift_mm=-bound if on_right else bound,
            worst_pivot_shift_mm=float(t if on_right else -t),
            replay_gap_mm=float(gap(bound)),replay_passes=passes(bound),
            next_error_mm=nxt if math.isfinite(nxt) else None,
            next_passes=passes(nxt) if math.isfinite(nxt) else None))
    return result


def _maximum_service_gap(interval,window_left,window_right,left_over,right_over,tolerance,
                         keepouts,origin,step,midpoint):
    from fractions import Fraction

    empty = dict(feasible=False,maximum_service_clearance_mm=None)
    if interval is None:
        return empty
    low,high = (Fraction(str(x)) for x in interval)
    i_min = math.ceil((low+tolerance-origin)/step)
    i_max = math.floor((high-tolerance-origin)/step)
    if i_min>i_max:
        return empty
    # Each unobstructed span has a tent-shaped clearance function. Its
    # best attainable grid point is one of the two nearest its apex.
    spans = []
    cursor = window_left
    for lo,hi in sorted(keepouts or ()):
        lo,hi = Fraction(str(lo)),Fraction(str(hi))
        if hi<window_left or lo>window_right:
            continue
        if lo>cursor:
            spans.append((cursor,lo))
        cursor = max(cursor,hi)
    if cursor<=window_right:
        spans.append((cursor,window_right))
    best = None
    for lo,hi in spans:
        apex = (lo+hi+left_over-right_over)/2
        floor = math.floor((apex-origin)/step)
        for candidate in (floor,floor+1):
            index = min(i_max,max(i_min,candidate))
            x = origin+index*step
            left,right = x-left_over-tolerance,x+right_over+tolerance
            gap = min(left-lo,hi-right)
            if gap<0:
                continue
            if gap==0 and any(left<=Fraction(str(b)) and right>=Fraction(str(a)) for a,b in keepouts or ()):
                continue
            score = (gap,-abs(x-midpoint),-index)
            if best is None or score>best:
                best = score
    if best is None:
        return empty
    gap,_,negative_index = best
    x = origin-negative_index*step
    gaps = _bracket_gaps(x-left_over-tolerance,x+right_over+tolerance,window_left,window_right,keepouts)
    rounded_gap = float(gap)
    if Fraction(str(rounded_gap))>gap:
        rounded_gap = math.nextafter(rounded_gap,0.)
    return dict(feasible=True,maximum_service_clearance_mm=rounded_gap,maximum_service_clearance_exact_mm=str(gap),
                recommended_index=-negative_index,recommended_x_mm=float(x),recommended_x_exact_mm=str(x),
                limiting_boundaries=[k for k,v in gaps.items() if v==gap])


def _pivot_placement(interval,xmin,xmax,pivot_location_tolerance_mm,pivot_grid_step_mm,pivot_grid_origin_mm,size_at,pivot_keepouts_mm,window,overhangs,service_clearance_mm,size_service):
    """Fit a toleranced nominal mounting coordinate to the verified interval."""
    from fractions import Fraction

    midpoint = (xmin+xmax)/2
    tolerance = Fraction(str(pivot_location_tolerance_mm or 0))
    placed = dict(location_tolerance_mm=float(tolerance),robust_nominal_interval_mm=None,
                  status="required_tilts_infeasible")
    reserve = Fraction(str(service_clearance_mm or 0))
    bracket = overhangs is not None or service_clearance_mm is not None
    left_over,right_over = (Fraction(str(v)) for v in (overhangs or (0,0)))
    window_left,window_right = (Fraction(str(v)) for v in window)
    if bracket:
        placed["bracket"] = dict(overhangs_mm=[float(v) for v in overhangs or (0,0)],physical_window_mm=list(window))
        if service_clearance_mm is not None:
            placed["bracket"]["required_service_clearance_mm"] = service_clearance_mm
    if interval is not None:
        lower = Fraction(str(interval[0]))+tolerance
        upper = Fraction(str(interval[1]))-tolerance
        placed["status"] = "location_tolerance_infeasible"
        if lower<=upper and bracket:
            lower = max(lower,window_left+left_over+tolerance+reserve)
            upper = min(upper,window_right-right_over-tolerance-reserve)
            placed["status"] = "bracket_window_infeasible"
        if lower<=upper:
            placed.update(status="feasible",robust_nominal_interval_mm=[float(lower),float(upper)],
                          robust_nominal_interval_exact_mm=[str(lower),str(upper)])
    if pivot_grid_step_mm is not None:
        step = Fraction(str(pivot_grid_step_mm))
        origin = Fraction(str(pivot_grid_origin_mm or 0))
        grid = dict(step_mm=float(step),origin_mm=float(origin),count=0,index_interval=None)
        placed["grid"] = grid
        if size_service:
            placed["service_clearance_sizing"] = _maximum_service_gap(interval,window_left,window_right,
                left_over,right_over,tolerance,pivot_keepouts_mm,origin,step,midpoint)
        if pivot_keepouts_mm:
            grid.update(keepouts_mm=[[float(v) for v in pair] for pair in pivot_keepouts_mm],remaining_index_ranges=[])
        if placed["status"]=="feasible":
            first,last = math.ceil((lower-origin)/step),math.floor((upper-origin)/step)
            if first>last:
                placed["status"] = "no_grid_point"
            else:
                ranges = []
                cursor = first
                for left,right in sorted(pivot_keepouts_mm or ()):
                    low_edge = (Fraction(str(left))-right_over-tolerance-reserve-origin)/step
                    high_edge = (Fraction(str(right))+left_over+tolerance+reserve-origin)/step
                    # Physical contact is excluded. Equality to a positive gap is permitted.
                    lo = max(first,math.floor(low_edge)+1 if reserve else math.ceil(low_edge))
                    hi = min(last,math.ceil(high_edge)-1 if reserve else math.floor(high_edge))
                    if hi<max(cursor,lo):
                        continue
                    if lo>cursor:
                        ranges.append([cursor,lo-1])
                    cursor = hi+1
                if cursor<=last:
                    ranges.append([cursor,last])
                if pivot_keepouts_mm:
                    grid.update(remaining_index_ranges=ranges,excluded_count=last-first+1-sum(b-a+1 for a,b in ranges))
                if not ranges:
                    placed["status"] = "all_grid_points_excluded"
                    return placed
                nearest = math.ceil((midpoint-origin)/step-Fraction(1,2))
                available = (max(a,min(nearest,b)) for a,b in ranges)
                index = min(available,key=lambda i:(abs(origin+i*step-midpoint),i))
                location = origin+index*step
                length = max(xmax-location,location-xmin)+tolerance
                grid.update(count=sum(b-a+1 for a,b in ranges),index_interval=ranges[0] if len(ranges)==1 else None,
                            coordinate_extents_mm=[float(origin+ranges[0][0]*step),float(origin+ranges[-1][1]*step)],
                            recommended_index=index,recommended_x_mm=float(location),
                            recommended_x_exact_mm=str(location),worst_lever_mm=float(length),
                            worst_case_tilt_sizing=size_at(length))
                if bracket:
                    left_edge,right_edge = location-left_over-tolerance,location+right_over+tolerance
                    gaps = _bracket_gaps(left_edge,right_edge,window_left,window_right,pivot_keepouts_mm)
                    smallest = min(gaps.values())
                    placed["bracket"].update(actual_extent_mm=[float(left_edge),float(right_edge)],
                        gaps_mm={key:float(v) for key,v in gaps.items()},minimum_gap_mm=float(smallest),
                        limiting_boundaries=[key for key,v in gaps.items() if v==smallest])
                    if service_clearance_mm is not None:
                        placed["bracket"]["minimum_residual_gap_mm"] = float(smallest-reserve)
    return placed


def _correct_mating_diameter(side,nominal,tolerance,residual,cos_pin):
    """Minimum representable nominal change with fixed tolerance and pose."""
    from fractions import Fraction
    import sys

    original = Fraction(nominal)
    gain = Fraction(1,2) if side=="housing" else -Fraction(1,2)/cos_pin
    exact = original-min(0,residual)/gain
    if exact>Fraction(sys.float_info.max) or exact<=tolerance:
        return dict(feasible=False,corrected_diameter_mm=None)
    diameter = float(exact)
    def replay(d):
        return residual+(Fraction(d)-original)*gain
    if replay(diameter)<0:
        diameter = math.nextafter(diameter,math.inf if gain>0 else -math.inf)
    if Fraction(diameter)<=tolerance:
        return dict(feasible=False,corrected_diameter_mm=None)
    result = dict(feasible=True,corrected_diameter_mm=diameter,signed_change_mm=float(Fraction(diameter)-original),
                  replay_radial_margin_mm=float(replay(diameter)))
    if diameter!=nominal:
        neighbor = math.nextafter(diameter,nominal)
        result.update(next_toward_original_mm=neighbor,next_radial_margin_mm=float(replay(neighbor)))
    return result


def _diameter_grid_repair(side,nominal,tolerance,step,residuals,cos_pin,*,registration_offset=None):
    """Search outward from the supplied drawing dimension in whole decimal increments."""
    from fractions import Fraction
    import sys

    gain = Fraction(1,2) if side=="housing" else -Fraction(1,2)/cos_pin
    direction = 1 if side=="housing" else -1
    start = Fraction(str(nominal))
    def evaluate(index):
        drawing = start+direction*index*step
        if drawing>Fraction(sys.float_info.max):
            return False,None,[]
        d = float(drawing)
        change = (Fraction(d)-Fraction(nominal))*gain
        margins = [r+change for r in residuals]
        return Fraction(d)>tolerance and min(margins)>=0,d,margins

    # Estimate an index from the passing binary64 diameter, then bisect the
    # monotone radial test over the admissible positive-diameter range.
    correction = _correct_mating_diameter(side,nominal,tolerance,min(residuals),cos_pin)
    if not correction["feasible"]:
        return dict(feasible=False)
    target = Fraction(correction["corrected_diameter_mm"])
    hi = max(0,math.ceil(direction*(target-start)/step))
    if side=="pin":
        hi = min(hi,max(0,math.ceil((start-tolerance)/step)-1))
    # A candidate just past an edge of the representable range can be invalid
    # while its neighbor already rounds to the passing boundary diameter.
    if not evaluate(hi)[0] and hi:
        hi-=1
    if not evaluate(hi)[0]:
        return dict(feasible=False)
    lo = -1
    while hi-lo>1:
        mid = (hi+lo)//2
        if evaluate(mid)[0]:
            hi = mid
        else:
            lo = mid
    _,d,margins = evaluate(hi)
    result = dict(feasible=True,increments=hi,diameter_mm=d,drawing_diameter_exact_mm=str(start+direction*hi*step),
                  endpoint_radial_margins_mm=list(map(float,margins)))
    if registration_offset is not None:
        remaining = min(margins)
        def inward(x):
            rounded = float(x)
            return math.nextafter(rounded,0.) if Fraction(rounded)>x else rounded
        result["registration_budget"] = dict(additional_mm=inward(remaining),exact_additional_mm=str(remaining),
            maximum_total_offset_mm=inward(registration_offset+remaining),
            controlling_endpoint_indices=[i for i,m in enumerate(margins) if m==remaining])
    if hi:
        result["previous_endpoint_radial_margins_mm"] = list(map(float,evaluate(hi-1)[2]))
    return result


def _solid_pin_bending(nominal,tolerance,load,span_mm,young_gpa,*,limits=None,size_span=False,span_drawing=None,support_stiffness_n_mm=None,size_support=False,size_right=False,right_retention=1,size_left_shortfall=False):
    """Simply supported solid round pin under a transverse midspan point load."""
    from fractions import Fraction

    d = (Fraction(nominal)-Fraction(tolerance))/1000
    span = Fraction(span_mm)/1000
    force = Fraction(load)
    second = Fraction(math.pi)*d**4/64
    stress_per_n = span*d/(8*second*10**6)
    bending_per_n = span**3*10**6/(48*Fraction(young_gpa)*10**9*second)
    settlement_per_n = 0
    support_pair = isinstance(support_stiffness_n_mm,(list,tuple))
    if support_stiffness_n_mm is not None:
        left,right = support_stiffness_n_mm if support_pair else (support_stiffness_n_mm,)*2
        left_per_n,right_per_n = Fraction(500)/Fraction(left),Fraction(500)/Fraction(right)
        settlement_per_n = (left_per_n+right_per_n)/2
    deflection_per_n = bending_per_n+settlement_per_n
    result = dict(nominal_diameter_mm=nominal,minimum_diameter_mm=float(d*1000),
                  peak_bending_stress_mpa=float(force*stress_per_n),midspan_deflection_um=float(force*deflection_per_n))
    if support_stiffness_n_mm is not None:
        result.update(reaction_per_support_n=float(force/2),support_settlement_um=float(force*settlement_per_n),
                      beam_bending_um=float(force*bending_per_n))
        if support_pair:
            result.update(support_stiffness_left_right_n_mm=[left,right],
                          support_settlement_left_right_um=[float(force*k) for k in (left_per_n,right_per_n)],
                          support_chord_rotation_rad=math.atan(float(force*(right_per_n-left_per_n)/(1000*Fraction(span_mm)))),
                          displacement_check_location="midspan")
            beam_m = force*bending_per_n/10**6
            ends_m = [force*k/10**6 for k in (left_per_n,right_per_n)]
            limit_m = Fraction(limits[1])/10**6 if limits is not None else max(ends_m)+beam_m
            peak = _span_displacement(*ends_m,beam_m,span,limit_m)
            result["full_span_displacement"] = dict(
                maximum_displacement_m_upper_bound=peak["absolute_upper_bound_m"],
                position_from_left_mm=peak["position_from_left_m"]*1000,
                span_fraction=peak["span_fraction"],all_positions_tied=not bool(force))
            if limits is not None:
                result["full_span_displacement"]["meets_midpoint_limit_everywhere"] = peak["passes"]
                # The normalized beam shape is independent of the positive load.
                # Compare the exact unit-load solution to the displacement budget per newton.
                def violations(applied_n):
                    applied = Fraction(applied_n)
                    if not applied:
                        return []
                    failed = []
                    if applied*stress_per_n>Fraction(limits[0]):
                        failed.append("stress")
                    if not _span_displacement(left_per_n,right_per_n,bending_per_n,span,
                                              Fraction(limits[1])/applied,verdict_only=True):
                        failed.append("full_span_deflection")
                    return failed

                safe,next_load = _last_passing_float(lambda f: not violations(f),math.inf)
                if size_left_shortfall:
                    def left_passes(fraction):
                        retained = 1-Fraction(str(fraction))
                        return force*stress_per_n<=Fraction(limits[0]) and _span_displacement(
                            ends_m[0]/retained,ends_m[1],beam_m,span,limit_m,verdict_only=True)
                    if left_passes(0.):
                        maximum,following = _last_passing_float(left_passes,1.)
                        budget = dict(status="feasible",maximum_fraction=maximum,
                                      next_fraction=following if following<1 else None)
                    else:
                        budget = dict(status="fails_at_nominal_left",maximum_fraction=None,next_fraction=None)
                    result["left_shortfall_budget"] = budget
                if size_right:
                    fixed_left = ends_m[0]
                    def right_passes(k):
                        settlement = force/(2*1000*Fraction(k)*right_retention) if k else 0
                        return _span_displacement(fixed_left,settlement,beam_m,span,limit_m,verdict_only=True)
                    sizing = dict(minimum_right_stiffness_n_mm=None,fixed_left_stiffness_n_mm=left)
                    if not force:
                        sizing["status"] = "any_positive_stiffness_zero_load"
                    elif force*stress_per_n>Fraction(limits[0]):
                        sizing["status"] = "stress_exceeds_limit"
                    elif not right_passes(None):
                        sizing["status"] = "infeasible_with_rigid_right_support"
                    else:
                        weaker,minimum = _last_passing_float(lambda k: not right_passes(k),math.inf)
                        if math.isfinite(minimum):
                            sizing.update(status="feasible",minimum_right_stiffness_n_mm=minimum,
                                          next_lower_stiffness_n_mm=weaker)
                        else:
                            sizing["status"] = "no_finite_representable_stiffness"
                    result["right_support_sizing"] = sizing
                failed = violations(load)
                result["full_span_load_screen"] = dict(
                    allowable_load_n=safe,passes=not failed,violations=failed,
                    next_load_n=next_load if math.isfinite(next_load) else None,
                    next_load_violations=violations(next_load) if math.isfinite(next_load) else [])
        else:
            result["support_stiffness_per_end_n_mm"] = support_stiffness_n_mm
    if limits is not None:
        capacities = dict(stress=Fraction(limits[0])/stress_per_n,deflection=Fraction(limits[1])/deflection_per_n)
        capacity = min(capacities.values())
        def inward(value):
            rounded = float(value)
            return math.nextafter(rounded,0.) if Fraction(rounded)>value else rounded
        result["static_load_screen"] = dict(max_stress_mpa=limits[0],max_deflection_um=limits[1],
            stress_margin_mpa=float(Fraction(limits[0])-force*stress_per_n),
            deflection_margin_um=float(Fraction(limits[1])-force*deflection_per_n),
            allowable_load_by_constraint_n={k:inward(v) for k,v in capacities.items()},
            allowable_load_n=inward(capacity),governing_constraints=[k for k,v in capacities.items() if v==capacity],
            remaining_load_n=float(capacity-force),passes=force<=capacity)
        if size_support:
            available = Fraction(limits[1])-force*bending_per_n
            sizing = dict(minimum_stiffness_per_end_n_mm=None,
                          rigid_deflection_headroom_um=float(available))
            if not force:
                sizing["status"] = "any_positive_stiffness_zero_load"
            elif force*stress_per_n>Fraction(limits[0]):
                sizing["status"] = "stress_exceeds_limit"
            elif available<=0:
                sizing["status"] = "rigid_support_only" if available==0 else "rigid_deflection_exceeds_limit"
            else:
                import sys
                threshold = 500*force/available
                if threshold>Fraction(sys.float_info.max):
                    sizing["status"] = "exceeds_finite_stiffness_range"
                else:
                    k = float(threshold)
                    if Fraction(k)<threshold:
                        k = math.nextafter(k,math.inf)
                    lower = math.nextafter(k,0.)
                    sizing.update(status="feasible",minimum_stiffness_per_end_n_mm=k,
                                  deflection_margin_um=float(available-500*force/Fraction(k)),
                                  next_lower_stiffness_n_mm=lower,
                                  next_lower_deflection_margin_um=float(available-500*force/Fraction(lower)) if lower else None)
            result["support_stiffness_sizing"] = sizing
        if size_span:
            result["support_span_sizing"] = _pin_span_sizing(
                span_mm,force*stress_per_n,force*bending_per_n,limits,span_drawing,force*settlement_per_n)
            if support_pair and span_drawing is not None:
                def span_failures(installed_mm):
                    scale = installed_mm/Fraction(span_mm)
                    failed = []
                    if force*stress_per_n*scale>Fraction(limits[0]):
                        failed.append("stress")
                    if not _span_displacement(*ends_m,beam_m*scale**3,installed_mm/1000,limit_m,verdict_only=True):
                        failed.append("full_span_deflection")
                    return failed
                whole_grid = (_pin_span_grid(span_drawing,span_failures) if force else
                              dict(status="unbounded_zero_load",maximum_nominal_span_mm=None))
                result["support_span_sizing"]["full_span_drawing_grid"] = whole_grid
    return result


def _pin_span_sizing(span_mm,stress,deflection,limits,span_drawing=None,settlement=0):
    """Stress scales with span and deflection with its cube at fixed midspan load."""
    from fractions import Fraction

    if stress==0 and deflection==0:
        result = dict(status="unbounded_zero_load",maximum_span_mm=None,required_reduction_mm=0.)
        if span_drawing is not None:
            result["drawing_grid"] = dict(status="unbounded_zero_load",maximum_nominal_span_mm=None)
        return result
    stress_limit,deflection_limit = map(Fraction,limits)
    def failures(candidate):
        scale = Fraction(candidate)/Fraction(span_mm)
        return [key for key,failed in (("stress",stress*scale>stress_limit),
                                       ("deflection",settlement+deflection*scale**3>deflection_limit)) if failed]

    maximum,following = _last_passing_float(lambda candidate: not failures(candidate),math.inf)
    if maximum==0:
        result = dict(status="no_positive_span",maximum_span_mm=0.,required_reduction_mm=None,
                    next_span_mm=following,next_span_violations=failures(following))
    else:
        result = dict(status="feasible",maximum_span_mm=maximum,required_reduction_mm=max(0.,span_mm-maximum),
                      next_span_mm=following if math.isfinite(following) else None,
                      next_span_violations=failures(following) if math.isfinite(following) else [])
    if settlement:
        result["support_settlement_um"] = float(settlement)
        result["settlement_exhausts_displacement_limit"] = settlement>=deflection_limit
    if span_drawing is not None:
        result["drawing_grid"] = _pin_span_grid(span_drawing,failures)
    return result


def _pin_span_grid(span_drawing,failures):
    """Select the largest positive nominal whose installed interval passes."""
    from fractions import Fraction

    step,tolerance = (Fraction(str(v)) for v in span_drawing)
    def replay(index):
        nominal = index*step
        ends = [nominal-tolerance,nominal+tolerance]
        violations = [failures(x) if x>0 else ["nonpositive_span"] for x in ends]
        return dict(grid_index=index,nominal_span_mm=float(nominal),installed_span_mm=list(map(float,ends)),
                    endpoint_violations=violations,passes=not any(violations))
    # Lower endpoint must remain positive. Beyond this first grid index,
    # both demands increase monotonically with nominal span.
    first = tolerance//step+1
    grid = dict(step_mm=float(step),installed_tolerance_mm=float(tolerance))
    if replay(first)["passes"]:
        low,high = first,2*first
        while not failures(high*step+tolerance):
            low,high = high,2*high
        while high-low>1:
            mid = (low+high)//2
            if failures(mid*step+tolerance):
                high = mid
            else:
                low = mid
        grid.update(status="feasible",selected=replay(low),next_step=replay(high))
    else:
        grid.update(status="no_passing_grid_span",first_positive_interval=replay(first))
    return grid



def _bending_limited_reserve(pin,housing,ptol,htol,step,end_margins,cos_pin,loading,limits,support_stiffness_n_mm=None,*,full_span=False):
    """A smaller pin increases radial clearance and raises bending demand monotonically."""
    from fractions import Fraction

    start = Fraction(str(pin))
    def assess(index):
        diameter = float(start-index*step)
        if Fraction(diameter)<=ptol:
            return dict(diameter_mm=diameter,passes=False,status="nonpositive_minimum_diameter")
        beam = _solid_pin_bending(diameter,ptol,*loading,limits=limits,support_stiffness_n_mm=support_stiffness_n_mm)
        screen = beam["full_span_load_screen"] if full_span else beam["static_load_screen"]
        return dict(diameter_mm=diameter,passes=screen["passes"],
                    status="bending_evaluated",bending=beam)
    if not assess(0)["passes"]:
        return dict(feasible=False,status="original_pin_fails_bending")
    low,high = 0,math.ceil(start/step)
    while high-low>1:
        mid = (low+high)//2
        if assess(mid)["passes"]:
            low = mid
        else:
            high = mid
    best = assess(low)
    change = (Fraction(pin)-Fraction(best["diameter_mm"]))/(2*cos_pin)
    margins = [m+change for m in end_margins["pin"]]
    maximum = min(margins)
    result = dict(feasible=False,pin_increments=low,pin=best,next_smaller_pin=assess(low+1),
                  pin_endpoint_reserves_mm=list(map(float,margins)))
    if maximum<0:
        return dict(result,status="insufficient_baseline_clearance")
    bore = _diameter_grid_repair("housing",housing,htol,step,[m-maximum for m in end_margins["housing"]],cos_pin)
    if not bore["feasible"]:
        return dict(result,status="no_matching_bore")
    limit = float(maximum)
    if Fraction(limit)>maximum:
        limit = math.nextafter(limit,0.)
    return dict(result,feasible=True,status="feasible",maximum_additional_reserve_mm=limit,
                maximum_additional_reserve_exact_mm=str(maximum),minimum_matching_bore=bore)


def _installed_span_reserve(pin,housing,ptol,htol,step,end_margins,cos_pin,loading,limits,supports,tolerance):
    from fractions import Fraction

    force,nominal,young = loading
    center,half_width = Fraction(str(nominal)),Fraction(str(tolerance))
    ends = (center-half_width,center+half_width)
    result = dict(nominal_span_mm=nominal,installed_span_mm=list(map(float,ends)))
    if ends[0]<=0:
        return dict(result,feasible=False,status="nonpositive_installed_span")
    # At fixed fractional position, support settlement stays fixed while the
    # bending displacement grows with span cubed and peak stress grows linearly.
    capacity = _bending_limited_reserve(pin,housing,ptol,htol,step,end_margins,cos_pin,
        (force,ends[1],young),limits,supports,full_span=True)
    result.update(capacity)
    candidates = {"original":pin}
    for key in ("pin","next_smaller_pin"):
        if key in capacity and capacity[key]["diameter_mm"]>ptol:
            candidates[key] = capacity[key]["diameter_mm"]
    replay = {}
    for name,diameter in candidates.items():
        rows = []
        for span in ends:
            beam = _solid_pin_bending(diameter,ptol,force,span,young,limits=limits,support_stiffness_n_mm=supports)
            screen = beam["full_span_load_screen"]
            rows.append(dict(span_mm=float(span),passes=screen["passes"],violations=screen["violations"],
                             peak_stress_mpa=beam["peak_bending_stress_mpa"],peak=beam["full_span_displacement"]))
        replay[name] = dict(nominal_diameter_mm=diameter,endpoints=rows)
    return dict(result,endpoint_replay=replay)


def _installed_support_sizing(pin,ptol,force,young,limits,nominal,tolerance):
    ends = (nominal-tolerance,nominal+tolerance)
    installed = dict(sizing_assumption="equal_stiffness_replacement_pair",nominal_span_mm=float(nominal),
                     installed_span_mm=list(map(float,ends)),qualification_load_n=force)
    upper = _solid_pin_bending(pin,ptol,force,ends[1],young,limits=limits,size_support=True)
    installed.update(upper["support_stiffness_sizing"])
    stiffness = installed["minimum_stiffness_per_end_n_mm"]
    if stiffness is None and force==0:
        stiffness = 1.0
        installed["zero_load_replay_stiffness_n_mm"] = stiffness
    installed["feasible"] = False
    if stiffness is not None:
        rows = [_solid_pin_bending(pin,ptol,force,end,young,limits=limits,support_stiffness_n_mm=(stiffness,stiffness))
                for end in ends]
        installed["endpoint_screens"] = [row["static_load_screen"] for row in rows]
        installed["whole_span_endpoint_screens"] = [row["full_span_load_screen"] for row in rows]
        installed["feasible"] = all(row["full_span_load_screen"]["passes"] for row in rows)
    return installed


def _offset_pin_screen(pin,ptol,load,young,limits,span,offset,supports,*,bound=False):
    """Pinned beam, point load, linear vertical end springs. Lengths in mm."""
    from fractions import Fraction
    length = Fraction(span)
    a = length/2+Fraction(str(offset))
    if not 0<=a<=length:
        raise ValueError("A pin load offset places the load outside an installed support span")
    b = length-a
    diameter = Fraction(pin)-Fraction(ptol)
    inertia = Fraction(math.pi)*diameter**4/64
    force = Fraction(load)
    reactions = [force*b/length,force*a/length]
    left,right = [r/Fraction(k) for r,k in zip(reactions,supports)]
    stress = force*a*b/length*diameter/(2*inertia)
    limit = Fraction(limits[1])/1000
    candidates = []
    upper = lower = Fraction(0)
    passes = True
    # Parameter u runs from either support toward the load as a fraction of span.
    # Each side has displacement near + linear*u - cubic*u**3.
    for from_left,near,far,side,opposite in ((True,left,right,a,b),(False,right,left,b,a)):
        extent = side/length
        cubic = force*opposite*length**2/(6*Fraction(young)*1000*inertia)
        linear = far-near+cubic*(1-(opposite/length)**2)
        for u in (0,extent):
            value = near+linear*u-cubic*u**3
            candidates.append((float(value),float(u if from_left else 1-u)))
            if bound:
                upper = max(upper,value)
                lower = max(lower,value)
            passes &= value<=limit
        if cubic and 0<linear<3*cubic*extent**2:
            square = linear/(3*cubic)
            u = math.sqrt(float(square))
            extra_squared = 4*cubic**2*square**3
            candidates.append((float(near)+math.sqrt(float(extra_squared)),u if from_left else 1-u))
            if bound:
                upper = max(upper,near+Fraction(_speed_bound(extra_squared,lower=True)))
                lower = max(lower,near+Fraction(_speed_bound(extra_squared,lower=False)))
            passes &= limit>=near and (limit-near)**2>=extra_squared
    peak,position = max(candidates,key=lambda point:point[0])
    result = dict(load_offset_mm=offset,installed_span_mm=float(length),load_position_from_left_mm=float(a),
                reactions_left_right_n=list(map(float,reactions)),peak_stress_mpa=float(stress),
                peak_displacement_um=peak*1000,peak_position_from_left_mm=position*float(length),
                stress_passes=stress<=Fraction(limits[0]),displacement_passes=passes,
                passes=passes and stress<=Fraction(limits[0]))
    if bound:
        result.update(upper_um=upper*1000,lower_um=lower*1000)
    return result


def _capacity_width(bounds,target):
    from fractions import Fraction
    width = Fraction(bounds["upper_load_n"])-Fraction(bounds["safe_load_n"])
    rounded = float(width)
    return dict(target_width_n=target,achieved_width_n=math.nextafter(rounded,math.inf) if Fraction(rounded)<width else rounded,
                width_status="achieved" if width<=Fraction(target) else "unresolved")


def _pin_load_position_search(pin,ptol,force,young,limits,span,half_range,supports,refine_budget=0,width_target=None,precision_callbacks=None,overload_demand=None):
    """Uniform coverage certificate and a locally refined numerical witness."""
    from fractions import Fraction
    radius = Fraction(str(half_range))
    if radius>span/2:
        raise ValueError("Pin load search range extends outside an installed support span")
    cells = 64
    step = 2*radius/cells
    inertia = Fraction(math.pi)*(Fraction(pin)-Fraction(ptol))**4/64
    # Reciprocity: at any observation point, displacement as a function of
    # load position has |curvature| <= F L/(4 EI). Spring settlement is affine.
    error_um = Fraction(force)*span*step**2/(32*Fraction(young)*inertia)
    adjusted = (limits[0],Fraction(limits[1])-error_um)
    def evaluate(offset,criteria,*,bound=False):
        return _offset_pin_screen(pin,ptol,force,young,criteria,span,offset,supports,bound=bound)

    offsets = [-radius+i*step for i in range(cells+1)]
    samples = [evaluate(x,adjusted,bound=True) for x in offsets]
    peak_index = max(range(len(samples)),key=lambda i:samples[i]["peak_displacement_um"])
    low,high = offsets[max(0,peak_index-1)],offsets[min(cells,peak_index+1)]
    for _ in range(3):
        local = [low+(high-low)*i/8 for i in range(9)]
        values = [evaluate(x,limits)["peak_displacement_um"] for x in local]
        i = max(range(9),key=values.__getitem__)
        low,high = local[max(0,i-1)],local[min(8,i+1)]
    witness = evaluate(local[i],limits)
    from collections import deque
    pending = deque()
    limiting = None
    leaf_upper = {}
    observed = max(samples+[evaluate(witness["load_offset_mm"],limits,bound=True)],key=lambda row:row["lower_um"])
    def record(left,right,error,first,last,parent_upper=None):
        nonlocal limiting,observed
        upper = max(first["upper_um"],last["upper_um"])+error
        leaf_upper[left,right] = min(upper,parent_upper) if parent_upper is not None else upper
        observed = max((observed,first,last),key=lambda row:row["lower_um"])
        if not(first["passes"] and last["passes"]):
            pending.append((left,right,error))
            return
        # Exact adjusted-limit checks already establish a nonnegative residual.
        margin = max(Fraction(0),Fraction(limits[1])-max(first["upper_um"],last["upper_um"])-error)
        if limiting is None or margin<limiting[0]:
            limiting = (margin,left,right,error)
    for j in range(cells):
        record(offsets[j],offsets[j+1],error_um,samples[j],samples[j+1])
    for j,row in enumerate(samples):
        if not row["passes"] and witness["passes"]:
            trial = evaluate(offsets[j],limits)
            if not trial["passes"]:
                witness = trial
    used = 0
    while pending and used<refine_budget and witness["passes"]:
        left,right,error = pending.popleft()
        middle = (left+right)/2
        used += 1
        trial = evaluate(middle,limits)
        if not trial["passes"] or trial["peak_displacement_um"]>witness["peak_displacement_um"]:
            witness = trial
        threshold = (limits[0],Fraction(limits[1])-error/4)
        first,mid,last = [evaluate(x,threshold,bound=True) for x in (left,middle,right)]
        parent_upper = leaf_upper.pop((left,right))
        record(left,middle,error/4,first,mid,parent_upper)
        record(middle,right,error/4,mid,last,parent_upper)
    certified = None
    if witness["passes"] and not pending:
        margin,left,right,error = limiting
        rounded = float(margin)
        if Fraction(rounded)>margin:
            rounded = math.nextafter(rounded,0.)
        certified = dict(lower_bound_um=rounded,interval_mm=[float(left),float(right)],
                         interpolation_allowance_um=float(error))
    def capacity_bounds():
        upper_peak = max(leaf_upper.values())
        if certified is not None:
            upper_peak = min(upper_peak,Fraction(limits[1])-Fraction(certified["lower_bound_um"]))
        allowable_stress = Fraction(limits[0])*8*inertia/(span*(Fraction(pin)-Fraction(ptol)))
        displacement_limit = Fraction(limits[1])*Fraction(force)
        low = min(allowable_stress,displacement_limit/upper_peak)
        high = min(allowable_stress,displacement_limit/observed["lower_um"])
        safe,ceiling = float(low),float(high)
        return dict(
            safe_load_n=math.nextafter(safe,0.) if Fraction(safe)>low else safe,
            upper_load_n=math.nextafter(ceiling,math.inf) if Fraction(ceiling)<high else ceiling,
            upper_constraint="stress" if high==allowable_stress else "displacement",
            upper_witness_offset_mm=0. if high==allowable_stress else float(observed["load_offset_mm"]))
    def refine_capacity(total_budget,purpose=None):
        nonlocal used,observed
        capacity = capacity_bounds()
        while certified is not None and used<total_budget:
            low,high = Fraction(capacity["safe_load_n"]),Fraction(capacity["upper_load_n"])
            needs_overload = purpose!="capacity_precision" and overload_demand is not None and low<overload_demand<=high
            needs_width = purpose!="overload_refinement" and width_target is not None and high-low>Fraction(width_target)
            if not (needs_overload or needs_width):
                break
            left,right = max(leaf_upper,key=leaf_upper.get)
            parent = leaf_upper.pop((left,right))
            middle = (left+right)/2
            child_error = error_um*((right-left)/(2*step))**2
            first,mid,last = [evaluate(x,limits,bound=True) for x in (left,middle,right)]
            for a,b,start,finish in ((left,middle,first,mid),(middle,right,mid,last)):
                leaf_upper[a,b] = min(parent,max(start["upper_um"],finish["upper_um"])+child_error)
            observed = max((observed,mid),key=lambda row:row["lower_um"])
            used += 1
            capacity = capacity_bounds()
        return capacity
    if force:
        capacity = refine_capacity(refine_budget if precision_callbacks is None else used)
    else:
        unit = _pin_load_position_search(pin,ptol,1,young,limits,span,half_range,supports,
                                         refine_budget if width_target is not None else 0,width_target,precision_callbacks,overload_demand)
        capacity = unit["capacity_bounds"]
        used = unit["bisections_used"]
    if width_target is not None:
        capacity.update(_capacity_width(capacity,width_target))
    position = float(witness["load_offset_mm"])
    result = dict(installed_span_mm=float(span),offset_range_mm=[-half_range,half_range],grid_intervals=cells,
                interpolation_allowance_um=float(error_um),estimated_critical_offset_mm=position,
                capacity_bounds=capacity,certified_displacement_margin=certified,witness=dict(witness,load_offset_mm=position),refinement_budget=refine_budget,
                bisections_used=used,unresolved_intervals=len(pending),
                status="witnessed_violation" if not witness["passes"] else "inconclusive" if pending else "bounded_pass")
    if precision_callbacks is not None and (width_target is not None or overload_demand is not None):
        def resume(additional,purpose):
            previous = result["bisections_used"]
            if force:
                bounds = refine_capacity(previous+additional,purpose)
                if width_target is not None:
                    bounds.update(_capacity_width(bounds,width_target))
                result.update(capacity_bounds=bounds,bisections_used=used,refinement_budget=previous+additional)
            else:
                unit_resume(additional,purpose)
                result.update(capacity_bounds=unit["capacity_bounds"],bisections_used=unit["bisections_used"],
                              refinement_budget=previous+additional)
            return result["bisections_used"]-previous
        if not force:
            unit_resume = precision_callbacks.pop()
        precision_callbacks.append(resume)
    return result


def _overload_screen(reference,factor,bounds):
    """Compare a decimal multiplier of the qualification load to outward capacity bounds."""
    from fractions import Fraction
    import sys
    demand = Fraction(reference)*Fraction(str(factor))
    if demand<=Fraction(bounds["safe_load_n"]):
        status = "verified"
    elif demand>Fraction(bounds["upper_load_n"]):
        status = "failed"
    else:
        status = "unresolved"
    rounded = None
    if demand<=Fraction(sys.float_info.max):
        rounded = float(demand)
        if Fraction(rounded)<demand:
            rounded = math.nextafter(rounded,math.inf)
    return dict(status=status,reference_qualification_load_n=reference,overload_factor=factor,
                required_load_exact_n=str(demand),required_load_rounded_up_n=rounded)


def _repaired_span_check(*args):
    row = _pin_load_position_search(*args)
    return dict(status=row["status"],capacity_bounds=row["capacity_bounds"])


def _rounded_pin_replay(minimum,original,step,ptol,end_margins,cos_pin,reserve,pivots,
                        load,young,limits,spans,search_range,supports):
    """Replay a larger drawing pin on the original shop grid at unchanged support settings."""
    from fractions import Fraction
    origin = Fraction(str(original))
    index = math.ceil((Fraction(minimum)-origin)/step)
    diameter = float(origin+index*step)
    change = (Fraction(diameter)-Fraction(original))/(2*cos_pin)
    margins = [r-change-Fraction(reserve) for r in end_margins]
    rows = [_pin_load_position_search(diameter,ptol,load,young,limits,span,search_range,supports)
            for span in spans]
    states = [row["status"] for row in rows]
    structural = ("failed" if "witnessed_violation" in states else "verified"
                  if all(state=="bounded_pass" for state in states) else "unresolved")
    recovery = None
    if min(margins)<0:
        limit = Fraction(ptol)+2*cos_pin*min(margins)
        recovery = dict(feasible_at_zero_tolerance=limit>=0,maximum_tolerance_mm=None,
                        drawing_tolerance_mm=None,verified=False)
        if limit>=0:
            maximum = float(limit)
            if Fraction(maximum)>limit:
                maximum = math.nextafter(maximum,0.)
            index = math.floor(limit/step)
            drawing = float(index*step)
            if Fraction(drawing)>limit:
                drawing = float((index-1)*step)
            repaired_margins = [m+(Fraction(ptol)-Fraction(drawing))/(2*cos_pin) for m in margins]
            checks = [_repaired_span_check(diameter,drawing,load,young,limits,span,search_range,supports)
                      for span in spans]
            recovery.update(maximum_tolerance_mm=maximum,drawing_tolerance_mm=drawing,
                pin_clearance_margins_mm=list(map(float,repaired_margins)),span_checks=checks,
                span_statuses=[row["status"] for row in checks],
                verified=min(repaired_margins)>=0 and all(row["status"]=="bounded_pass" for row in checks))
    return dict(nominal_diameter_mm=diameter,structural_status=structural,
                symmetric_pin_tolerance_repair=recovery,
                installed_span_checks=[dict(span_mm=float(span),status=state) for span,state in zip(spans,states)],
                pivot_endpoints_mm=list(map(float,pivots)),pin_clearance_margins_mm=list(map(float,margins)),
                pin_clearance_passes=min(margins)>=0,verified=structural=="verified" and min(margins)>=0)


def _support_capacity_order(options,minimum_gain_n=None):
    """Identify possible capacity leaders using inclusive structural capacity bounds."""
    eligible = [row for row in options if row["verified"]]
    highest_lower = max((row["safe_load_n"] for row in eligible),default=None)
    possible = [row["nominal_support_n_mm"] for row in eligible if row["upper_load_n"]>=highest_lower]
    result = dict(possible_highest_verified_grades_n_mm=possible,
                unique_capacity_leader_n_mm=possible[0] if len(possible)==1 else None)
    if minimum_gain_n is not None and eligible:
        from fractions import Fraction
        base = min(eligible,key=lambda row:row["nominal_support_n_mm"])
        target = Fraction(str(minimum_gain_n))
        gains = []
        for row in eligible:
            if row is base:
                continue
            lo = Fraction(row["safe_load_n"])-Fraction(base["upper_load_n"])
            hi = Fraction(row["upper_load_n"])-Fraction(base["safe_load_n"])
            lower,upper = float(lo),float(hi)
            gains.append(dict(nominal_support_n_mm=row["nominal_support_n_mm"],
                gain_lower_n=math.nextafter(lower,-math.inf) if Fraction(lower)>lo else lower,
                gain_upper_n=math.nextafter(upper,math.inf) if Fraction(upper)<hi else upper,
                status="verified" if lo>=target else "failed" if hi<target else "unresolved"))
        result["upgrade_gain"] = dict(reference_nominal_n_mm=base["nominal_support_n_mm"],
                                      required_gain_n=minimum_gain_n,candidates=gains)
    return result


def _compare_repaired_pins(drawings,grades,load,young,limits,spans,search_range,left,right_retention,minimum_gain_n=None,gain_refinements=0):
    """Group identical repaired drawings and reuse prior structural replays by grade."""
    from fractions import Fraction
    comparisons = []
    for (diameter,tolerance), (margins, evaluated) in drawings.items():
        options = []
        for grade in sorted(grades):
            checks = evaluated.get(grade)
            if checks is None:
                checks = [_repaired_span_check(diameter,tolerance,load,young,limits,span,search_range,
                          (left,right_retention*Fraction(grade))) for span in spans]
            states = [row["status"] for row in checks]
            index = min(range(len(checks)),key=lambda i:checks[i]["capacity_bounds"]["safe_load_n"])
            safe = checks[index]["capacity_bounds"]["safe_load_n"]
            headroom = Fraction(safe)-load
            lower = float(headroom)
            if Fraction(lower)>headroom:
                lower = math.nextafter(lower,-math.inf)
            verified = min(margins)>=0 and all(state=="bounded_pass" for state in states)
            options.append(dict(nominal_support_n_mm=grade,span_statuses=states,verified=verified,
                safe_load_n=safe,upper_load_n=min(row["capacity_bounds"]["upper_load_n"] for row in checks),
                safe_limiting_span_mm=float(spans[index]),structural_headroom_lower_bound_n=lower))
        order = _support_capacity_order(options,minimum_gain_n)
        if gain_refinements and "upgrade_gain" in order:
            decision = order["upgrade_gain"]
            targets = {r["nominal_support_n_mm"] for r in decision["candidates"] if r["status"]=="unresolved"}
            if targets:
                targets.add(decision["reference_nominal_n_mm"])
            refined = []
            for option in options:
                grade = option["nominal_support_n_mm"]
                if grade not in targets or option["upper_load_n"]<=math.nextafter(option["safe_load_n"],math.inf):
                    continue
                trials = [_pin_load_position_search(diameter,tolerance,load,young,limits,span,search_range,
                          (left,right_retention*Fraction(grade)),gain_refinements,width_target=0.) for span in spans]
                governing = min(trials,key=lambda t:t["capacity_bounds"]["safe_load_n"])
                safe = governing["capacity_bounds"]["safe_load_n"]
                headroom = Fraction(safe)-load
                lower = float(headroom)
                option.update(safe_load_n=safe,upper_load_n=min(t["capacity_bounds"]["upper_load_n"] for t in trials),
                    safe_limiting_span_mm=governing["installed_span_mm"],
                    structural_headroom_lower_bound_n=math.nextafter(lower,-math.inf) if Fraction(lower)>headroom else lower)
                refined.append(dict(nominal_support_n_mm=grade,bisections_by_span=[t["bisections_used"] for t in trials]))
            order = _support_capacity_order(options,minimum_gain_n)
            order["upgrade_gain"]["refinement"] = dict(per_span_budget=gain_refinements,grades=refined,
                initial_candidates=decision["candidates"])
        comparisons.append(dict(nominal_pin_mm=diameter,diameter_tolerance_mm=tolerance,
            installed_spans_mm=list(map(float,spans)),pin_clearance_margins_mm=margins,candidates=options,
            capacity_order=order,
            lowest_verified_nominal_n_mm=next((o["nominal_support_n_mm"] for o in options if o["verified"]),None)))
    return comparisons


def _installed_right_support_sizing(pin,ptol,force,young,limits,nominal,tolerance,supports,shortfall=None,catalog=None,left_shortfall=None,load_offsets=None,search_range=None,refine_budget=0,shared_budget=None,range_margin_um=None,width_target=None,overload_factor=None):
    from fractions import Fraction
    ends = (nominal-tolerance,nominal+tolerance)
    upper = _solid_pin_bending(pin,ptol,force,ends[1],young,limits=limits,support_stiffness_n_mm=supports,size_right=True)
    result = dict(upper["right_support_sizing"],nominal_span_mm=float(nominal),qualification_load_n=force,feasible=False)
    def replay(right,left=supports[0]):
        rows = []
        for span in ends:
            row = _solid_pin_bending(pin,ptol,force,span,young,limits=limits,support_stiffness_n_mm=(left,right))
            rows.append(dict(installed_span_mm=float(span),passes=row["full_span_load_screen"]["passes"],
                             peak=row["full_span_displacement"],load_screen=row["full_span_load_screen"]))
        return rows

    if result["status"] in ("feasible","any_positive_stiffness_zero_load"):
        right = result["minimum_right_stiffness_n_mm"] or supports[1]
        result["endpoint_replay"] = replay(right)
        result["feasible"] = all(row["passes"] for row in result["endpoint_replay"])
    if shortfall is not None:
        retention = 1-Fraction(str(shortfall))
        inverse = _solid_pin_bending(pin,ptol,force,ends[1],young,limits=limits,support_stiffness_n_mm=supports,
                                     size_right=True,right_retention=retention)["right_support_sizing"]
        nominal_k = inverse["minimum_right_stiffness_n_mm"]
        supplier = dict(status=inverse["status"],shortfall_fraction=shortfall,minimum_nominal_n_mm=nominal_k,
                        next_lower_nominal_n_mm=inverse.get("next_lower_stiffness_n_mm"),feasible=False)
        if nominal_k is not None or force==0:
            replay_nominal = nominal_k if nominal_k is not None else supports[1]
            effective = Fraction(replay_nominal)*retention
            supplier.update(replay_nominal_n_mm=replay_nominal,lower_stiffness_n_mm=float(effective),
                            lower_stiffness_exact_n_mm=str(effective),endpoint_replay=replay(effective))
            supplier["feasible"] = all(row["passes"] for row in supplier["endpoint_replay"])
        result["supplier_rating"] = supplier
    if catalog is not None:
        retention = 1-Fraction(str(shortfall or 0))
        retained_left = Fraction(supports[0])*(1-Fraction(str(left_shortfall or 0)))
        adjusted_limit = Fraction(limits[1])-Fraction(range_margin_um or 0)
        if adjusted_limit<0:
            raise ValueError("Pin range margin exceeds the displacement limit")
        options = []
        remaining_budget = shared_budget
        allocations = []
        have_verified = False
        overload_demand = None if overload_factor is None else Fraction(force)*Fraction(str(overload_factor))
        for rating in sorted(catalog):
            effective = Fraction(rating)*retention
            rows = replay(effective,retained_left)
            sizing = _solid_pin_bending(pin,ptol,force,ends[1],young,limits=limits,
                support_stiffness_n_mm=(supports[0],effective),size_left_shortfall=True)["left_shortfall_budget"]
            maximum = sizing["maximum_fraction"]
            boundary = maximum if maximum is not None else 0.
            sizing["endpoint_replay"] = replay(effective,Fraction(supports[0])*(1-Fraction(str(boundary))))
            if sizing["next_fraction"] is not None:
                sizing["next_endpoint_replay"] = replay(effective,Fraction(supports[0])*(1-Fraction(str(sizing["next_fraction"]))))
            capacity = min(row["load_screen"]["allowable_load_n"] for row in rows)
            headroom = Fraction(capacity)-Fraction(force)
            margin = float(headroom)
            if Fraction(margin)>headroom:
                margin = math.nextafter(margin,-math.inf)
            options.append(dict(nominal_n_mm=rating,guaranteed_stiffness_n_mm=float(effective),
                                allowable_load_n=capacity,headroom_at_qualification_n=margin,endpoint_replay=rows,left_shortfall_budget=sizing,
                                passes=all(row["passes"] for row in rows)))
            if load_offsets is not None:
                cases = [_offset_pin_screen(pin,ptol,force,young,limits,end,offset,(retained_left,effective))
                         for offset in load_offsets for end in ends]
                options[-1]["specified_load_offsets"] = dict(passes=all(case["passes"] for case in cases),cases=cases)
            if search_range is not None:
                callbacks = [None,None]
                def search(index,budget):
                    deferred = [] if shared_budget is not None and (width_target is not None or overload_demand is not None) else None
                    report = _pin_load_position_search(pin,ptol,force,young,(limits[0],adjusted_limit),ends[index],
                        search_range,(retained_left,effective),budget,width_target,deferred,overload_demand)
                    if deferred:
                        callbacks[index] = deferred[0]
                    return report
                searches = [search(i,refine_budget if shared_budget is None else 0) for i in range(len(ends))]
                overload_impossible = overload_demand is not None and any(
                    Fraction(item["capacity_bounds"]["upper_load_n"])<overload_demand for item in searches)
                if shared_budget is not None and not have_verified and not overload_impossible and not any(
                        item["status"]=="witnessed_violation" for item in searches):
                    for i,item in enumerate(searches):
                        if remaining_budget and item["status"]=="inconclusive":
                            budget = min(remaining_budget,refine_budget) if refine_budget else remaining_budget
                            searches[i] = search(i,budget)
                            used = searches[i]["bisections_used"]
                            remaining_budget -= used
                            allocations.append(dict(nominal_n_mm=rating,installed_span_mm=float(ends[i]),bisections=used,
                                                    purpose="qualification"))
                            if searches[i]["status"]=="witnessed_violation":
                                break
                    if all(item["status"]=="bounded_pass" for item in searches):
                        def spend(i,purpose):
                            nonlocal remaining_budget
                            prior = searches[i]["bisections_used"]
                            budget = min(remaining_budget,refine_budget-prior) if refine_budget else remaining_budget
                            if budget:
                                used = callbacks[i](budget,purpose)
                                remaining_budget -= used
                                allocations.append(dict(nominal_n_mm=rating,installed_span_mm=float(ends[i]),
                                                        bisections=used,purpose=purpose))
                        ordered = sorted(range(len(ends)),key=lambda i: searches[i]["capacity_bounds"]["safe_load_n"])
                        if overload_demand is not None:
                            for i in ordered:
                                bounds = searches[i]["capacity_bounds"]
                                if Fraction(bounds["safe_load_n"])<overload_demand:
                                    if overload_demand<=Fraction(bounds["upper_load_n"]):
                                        spend(i,"overload_refinement")
                                    if Fraction(searches[i]["capacity_bounds"]["safe_load_n"])<overload_demand:
                                        break
                        overload_verified = overload_demand is None or all(
                            Fraction(item["capacity_bounds"]["safe_load_n"])>=overload_demand for item in searches)
                        if overload_verified and width_target is not None:
                            for i in ordered:
                                grade_low = min(item["capacity_bounds"]["safe_load_n"] for item in searches)
                                grade_high = min(item["capacity_bounds"]["upper_load_n"] for item in searches)
                                if Fraction(grade_high)-Fraction(grade_low)<=Fraction(width_target):
                                    break
                                if searches[i]["capacity_bounds"]["width_status"]=="unresolved":
                                    spend(i,"capacity_precision")
                have_verified |= all(item["status"]=="bounded_pass" and
                                     (overload_demand is None or Fraction(item["capacity_bounds"]["safe_load_n"])>=overload_demand)
                                     for item in searches)
                options[-1]["load_position_search"] = searches
                lower_end = min(searches,key=lambda end:end["capacity_bounds"]["safe_load_n"])
                upper_end = min(searches,key=lambda end:end["capacity_bounds"]["upper_load_n"])
                options[-1]["range_capacity_bounds"] = dict(
                    safe_load_n=lower_end["capacity_bounds"]["safe_load_n"],safe_limiting_span_mm=lower_end["installed_span_mm"],
                    upper_load_n=upper_end["capacity_bounds"]["upper_load_n"],upper_limiting_span_mm=upper_end["installed_span_mm"],
                    upper_constraint=upper_end["capacity_bounds"]["upper_constraint"],
                    upper_witness_offset_mm=upper_end["capacity_bounds"]["upper_witness_offset_mm"])
                if overload_factor is not None:
                    options[-1]["overload_screen"] = _overload_screen(force,overload_factor,options[-1]["range_capacity_bounds"])
                if width_target is not None:
                    bounds = options[-1]["range_capacity_bounds"]
                    bounds.update(_capacity_width(bounds,width_target))
                options[-1]["certified_range_displacement_margin"] = None
                if all(item["status"]=="bounded_pass" for item in searches):
                    worst = min(searches,key=lambda item:item["certified_displacement_margin"]["lower_bound_um"])
                    options[-1]["certified_range_displacement_margin"] = dict(
                        worst["certified_displacement_margin"],installed_span_mm=worst["installed_span_mm"])
                    if range_margin_um is not None:
                        certificate = options[-1]["certified_range_displacement_margin"]
                        residual = certificate["lower_bound_um"]
                        total = Fraction(residual)+Fraction(range_margin_um)
                        rounded = float(total)
                        certificate.update(above_requested_margin_um=residual,
                            lower_bound_um=math.nextafter(rounded,0.) if Fraction(rounded)>total else rounded)
        result["catalog"] = dict(shortfall_fraction=shortfall or 0,left_shortfall_fraction=left_shortfall or 0,
            retained_left_nominal_n_mm=supports[0],retained_left_guaranteed_n_mm=float(retained_left),candidates=options,
            lowest_passing_nominal_n_mm=next((row["nominal_n_mm"] for row in options if row["passes"]),None))
        if overload_factor is not None:
            grades = {key:[row["nominal_n_mm"] for row in options if row["overload_screen"]["status"]==key]
                      for key in ("verified","unresolved","failed")}
            from bisect import bisect_right
            # Linear response under a centered load: scaling the force preserves
            # each grade's peak location. Compare everyone at the longer span.
            peaks = {row["nominal_n_mm"]: row["endpoint_replay"][-1]["peak"] for row in options}
            def overload_peak(rating):
                peak = peaks[rating]
                return dict(nominal_n_mm=rating, position_from_left_mm=peak["position_from_left_mm"],
                            peak_displacement_um=float(Fraction(peak["maximum_displacement_m_upper_bound"])
                                                       * Fraction(str(overload_factor)) * 10**6))

            by_grade = {row["nominal_n_mm"]:row for row in options}
            replacements = []
            for failed_rating in grades["failed"]:
                index = bisect_right(grades["verified"], failed_rating)
                next_verified = grades["verified"][index] if index < len(grades["verified"]) else None
                first_unknown = bisect_right(grades["unresolved"], failed_rating)
                nearest_unknown = (grades["unresolved"][first_unknown]
                                   if first_unknown < len(grades["unresolved"]) else None)
                if next_verified is not None and nearest_unknown is not None and nearest_unknown > next_verified:
                    nearest_unknown = None
                replacements.append(dict(failed_nominal_n_mm=failed_rating,
                    next_verified_nominal_n_mm=next_verified,
                    nearest_intervening_unresolved_n_mm=nearest_unknown,
                    verified_minus_failed_nominal_n_mm=(
                        None if next_verified is None else next_verified - failed_rating),
                    verified_minus_nearest_unresolved_nominal_n_mm=(
                        None if next_verified is None or nearest_unknown is None else next_verified - nearest_unknown)))
                comparison = None
                if next_verified is not None:
                    failed_peak, verified_peak = overload_peak(failed_rating), overload_peak(next_verified)
                    comparison = dict(load_exact_n=str(overload_demand), load_offset_from_midspan_mm=0,
                        installed_span_mm=float(ends[1]), failed_grade=failed_peak, verified_grade=verified_peak,
                        nearest_unresolved_grade=overload_peak(nearest_unknown) if nearest_unknown is not None else None,
                        reduction_from_failed_um=failed_peak["peak_displacement_um"] - verified_peak["peak_displacement_um"])
                replacements[-1]["centered_load_deflection_comparison"] = comparison
                bounds = by_grade[failed_rating]["range_capacity_bounds"]
                span = next(end for end in ends if float(end)==bounds["upper_limiting_span_mm"])
                offset = bounds["upper_witness_offset_mm"]
                def at_witness(rating):
                    site = _offset_pin_screen(pin,ptol,overload_demand,young,(limits[0],adjusted_limit),
                                              span,offset,(retained_left,Fraction(rating)*retention))
                    site.update(nominal_n_mm=rating,
                        local_displacement_margin_um=float(adjusted_limit-Fraction(site["peak_displacement_um"])),
                        local_bending_stress_margin_mpa=float(Fraction(limits[0])-Fraction(site["peak_stress_mpa"])),
                        full_range_overload_status=by_grade[rating]["overload_screen"]["status"])
                    return site
                witness = dict(load_exact_n=str(overload_demand),source_nominal_n_mm=failed_rating,
                    adjusted_displacement_limit_um=float(adjusted_limit),bending_stress_limit_mpa=float(limits[0]),
                    upper_constraint=bounds["upper_constraint"],failed_grade=at_witness(failed_rating),
                    verified_grade=None if next_verified is None else at_witness(next_verified),
                    nearest_unresolved_grade=None if nearest_unknown is None else at_witness(nearest_unknown))
                if bounds["upper_constraint"] == "stress" and not witness["failed_grade"]["stress_passes"]:
                    import sys
                    a = span/2 + Fraction(str(offset))
                    moment = overload_demand*a*(span-a)/span
                    # For a solid circular section, sigma = 32 M / (pi d^3).
                    def undersized(diameter):
                        actual = Fraction(diameter)-Fraction(ptol)
                        return actual<=0 or Fraction(math.pi)*Fraction(limits[0])*actual**3 < 32*moment
                    sizing = dict(minimum_nominal_mm=None,diameter_tolerance_mm=float(ptol),replay=None)
                    if not undersized(sys.float_info.max):
                        previous, nominal_d = _last_passing_float(undersized,sys.float_info.max)
                        trial = _offset_pin_screen(nominal_d,ptol,overload_demand,young,(limits[0],adjusted_limit),
                            span,offset,(retained_left,Fraction(failed_rating)*retention))
                        sizing.update(minimum_nominal_mm=nominal_d,previous_failing_nominal_mm=previous,
                                      replay=trial)
                    witness["local_stress_diameter_sizing"] = sizing
                replacements[-1]["failed_grade_witness_comparison"] = witness
            result["catalog"]["overload_selection"] = dict(grades,
                lowest_verified_nominal_n_mm=min(grades["verified"],default=None),
                replacements_for_failed_grades=replacements)
        if load_offsets is not None:
            result["catalog"]["lowest_passing_at_specified_offsets_n_mm"] = next(
                (row["nominal_n_mm"] for row in options if row["specified_load_offsets"]["passes"]),None)
        if search_range is not None:
            verified,unresolved,failed = [],[],[]
            for row in options:
                statuses = [end["status"] for end in row["load_position_search"]]
                if "witnessed_violation" in statuses:
                    failed.append(row["nominal_n_mm"])
                elif all(status=="bounded_pass" for status in statuses):
                    verified.append(row["nominal_n_mm"])
                else:
                    unresolved.append(row["nominal_n_mm"])
            lowest = min(verified,default=None)
            unresolved_below = [grade for grade in unresolved if lowest is None or grade<lowest]
            if lowest is None:
                status = "inconclusive" if unresolved else "all_grades_failed"
            else:
                status = "lower_grades_unresolved" if unresolved_below else "lowest_verified"
            result["catalog"]["load_range_selection"] = dict(
                status=status,lowest_verified_nominal_n_mm=lowest,verified_n_mm=verified,
                unresolved_n_mm=unresolved,witnessed_failures_n_mm=failed,
                unresolved_below_selected_n_mm=unresolved_below if lowest is not None else [])
            if range_margin_um is not None:
                rounded = float(adjusted_limit)
                result["catalog"]["load_range_selection"]["displacement_requirement"] = dict(
                    original_limit_um=limits[1],required_margin_um=range_margin_um,
                    adjusted_limit_um=math.nextafter(rounded,0.) if Fraction(rounded)>adjusted_limit else rounded,
                    adjusted_limit_exact_um=str(adjusted_limit))
            if shared_budget is not None:
                result["catalog"]["load_range_selection"]["shared_refinement"] = dict(
                    budget=shared_budget,used=shared_budget-remaining_budget,remaining=remaining_budget,
                    allocations=allocations)

    return result


def _requested_reserve_design(repairs,beam,pivots,reserve,ptol,loading,limits,supports,span_drawing,extra_load=None):
    from fractions import Fraction

    reasons = [f"{side}_diameter_grid_infeasible" for side,repair in repairs.items() if not repair["feasible"]]
    result = dict(feasible=False,additional_radial_reserve_mm=reserve,rejection_reasons=reasons)
    if reasons:
        return result
    result["pivot_replay"] = [dict(pivot_x_mm=float(p),remaining_radial_margin_mm={
        side:repair["endpoint_radial_margins_mm"][i] for side,repair in repairs.items()})
        for i,p in enumerate(pivots)]
    budgets = {side:repair["registration_budget"] for side,repair in repairs.items()}
    common = min(Fraction(b["exact_additional_mm"]) for b in budgets.values())
    result["additional_registration_budget"] = dict(
        interfaces={side:dict(additional_mm=b["additional_mm"],maximum_total_offset_mm=b["maximum_total_offset_mm"],
                              limiting_pivots_mm=[float(pivots[i]) for i in b["controlling_endpoint_indices"]])
                    for side,b in budgets.items()},
        common_additional_mm=min(b["additional_mm"] for b in budgets.values()),
        limiting_interfaces=[side for side,b in budgets.items() if Fraction(b["exact_additional_mm"])==common])
    force,reference,young = loading
    applied = force
    if extra_load is not None:
        target = Fraction(force)+Fraction(extra_load)
        applied = float(target)
        if Fraction(applied)<target:
            applied = math.nextafter(applied,math.inf)
        result.update(design_load_n=force,requested_additional_load_n=extra_load,qualification_load_n=applied)
        beam = _solid_pin_bending(repairs["pin"]["diameter_mm"],ptol,applied,reference,young,
            limits=limits,size_span=True,span_drawing=span_drawing,support_stiffness_n_mm=supports)
    grid = beam["support_span_sizing"]["full_span_drawing_grid"]
    step,tolerance = (Fraction(str(v)) for v in span_drawing)
    if grid["status"]=="no_passing_grid_span":
        failed = grid["first_positive_interval"]
        reasons.extend(sorted(set(v for row in failed["endpoint_violations"] for v in row)))
        result["first_positive_spacing"] = failed
        return result
    if grid["status"]=="unbounded_zero_load":
        # Choose a concrete drawing near the reference when strength imposes no upper bound.
        index = max(tolerance//step+1,round(Fraction(str(reference))/step))
    else:
        index = grid["selected"]["grid_index"]
    nominal = index*step
    pin = repairs["pin"]["diameter_mm"]
    endpoints = []
    for end,span in (("lower",nominal-tolerance),("upper",nominal+tolerance)):
        row = _solid_pin_bending(pin,ptol,applied,span,young,limits=limits,support_stiffness_n_mm=supports)
        screen = row["full_span_load_screen"]
        endpoints.append(dict(end=end,installed_span_mm=float(span),peak_stress_mpa=row["peak_bending_stress_mpa"],
                              peak_displacement=row["full_span_displacement"],passes=screen["passes"],
                              load_screen=screen))
        reasons.extend(v for v in screen["violations"] if v not in reasons)
    if extra_load is not None:
        result["next_spacing_at_qualification_load"] = grid.get("next_step")
    capacity = min(row["load_screen"]["allowable_load_n"] for row in endpoints)
    governing = [row for row in endpoints if row["load_screen"]["allowable_load_n"]==capacity]
    reserve = Fraction(capacity)-Fraction(force)
    remaining = float(reserve)
    if Fraction(remaining)>reserve:
        remaining = math.nextafter(remaining,-math.inf)
    result["installed_static_load_capacity"] = dict(
        design_load_n=force,allowable_load_n=capacity,remaining_load_n=remaining,
        next_load_n=governing[0]["load_screen"]["next_load_n"],
        governing_endpoints=[dict(end=row["end"],installed_span_mm=row["installed_span_mm"],
            next_load_violations=row["load_screen"]["next_load_violations"]) for row in governing])
    result.update(feasible=not reasons,nominal_pin_mm=pin,nominal_housing_bore_mm=repairs["housing"]["diameter_mm"],
                  nominal_support_span_mm=float(nominal),installed_span_tolerance_mm=float(tolerance),
                  spacing_grid_index=index,spacing_status=grid["status"],spacing_replay=endpoints)
    return result


def check_collision_fit(path, housing_bore_mm, pin_diameter_mm, radial_clearance_mm=0., *,
                        pocket_x_mm=None, end_clearance_mm=None, axial_step_mm=None, axial_uncertainty_mm=None, axial_stroke_mm=None, size_end_relief=False,
                        relief_step_mm=None, max_left_relief_mm=None, max_right_relief_mm=None,
                        left_cut_error_mm=None, right_cut_error_mm=None,
                        left_plane_tolerance_mm=None, right_plane_tolerance_mm=None,
                        housing_diameter_tolerance_mm=None, pin_diameter_tolerance_mm=None,
                        housing_axis_offset_mm=None, pin_axis_offset_mm=None,
                        housing_axis_tilt_deg=None, pin_axis_tilt_deg=None, mating_axis_pivot_x_mm=None, size_mating_axis_tilts=False,
                        mating_pivot_window_mm=None, size_mating_pivot_interval=False,
                        pivot_location_tolerance_mm=None, pivot_grid_step_mm=None, pivot_grid_origin_mm=None, pivot_keepouts_mm=None, pivot_keepout_tolerances_mm=None,
                        pivot_bracket_overhangs_mm=None, pivot_overhang_oversize_mm=None, pivot_service_clearance_mm=None, size_pivot_service_clearance=False,
                        size_pivot_location_tolerance=False, pivot_shop_tolerances_mm=None, size_shop_keepout_tolerances=False,
                        pivot_channel_shop_tolerances_mm=None, shop_additional_service_margin_mm=None, size_shop_additional_margin=False,
                        shop_angular_headroom_deg=None, shop_grid_origin_tolerance_mm=None, size_shop_grid_origin_tolerance=False,shop_datum_grades_mm=None,shop_revision_caps_mm=None,diameter_repair_step_mm=None,diameter_pivot_tolerance_mm=None,diameter_repair_reserve_mm=None,pin_bending=None,pin_bending_limits=None,pin_span_drawing_mm=None,pin_support_stiffness_n_mm=None,size_pin_support_at_mm=None,pin_load_reserve_n=None,pin_right_support_shortfall=None,pin_right_support_catalog=None,pin_left_support_shortfall=None,pin_load_offsets_mm=None,pin_load_search_mm=None,pin_load_refinements=0,pin_shared_refinements=None,pin_range_margin_um=None,pin_capacity_width_n=None,pin_overload_factor=None,pin_min_capacity_gain_n=None,pin_gain_refinements=0):
    """Check coaxial cylindrical counterparts against the emitted axial box compound."""
    from xml.etree import ElementTree as ET

    if any(type(v) not in (float,int) or not math.isfinite(v) or v<0
           for v in (housing_bore_mm,pin_diameter_mm,radial_clearance_mm)) or housing_bore_mm<=0 or pin_diameter_mm<=0:
        raise ValueError("Housing and pin diameters must be positive and required radial clearance nonnegative")
    from fractions import Fraction
    if diameter_repair_step_mm is not None and (type(diameter_repair_step_mm) not in (int,float) or
            not math.isfinite(diameter_repair_step_mm) or diameter_repair_step_mm<=0 or mating_axis_pivot_x_mm is None):
        raise ValueError("Diameter grid sizing requires a positive finite step and mating pivot")
    if diameter_repair_reserve_mm is not None and (diameter_repair_step_mm is None or
            type(diameter_repair_reserve_mm) not in (int,float) or not math.isfinite(diameter_repair_reserve_mm)
            or diameter_repair_reserve_mm<0):
        raise ValueError("Additional radial reserve must be finite and nonnegative and requires diameter grid sizing")
    if diameter_pivot_tolerance_mm is not None and (diameter_repair_step_mm is None or
            type(diameter_pivot_tolerance_mm) not in (int,float) or not math.isfinite(diameter_pivot_tolerance_mm)
            or diameter_pivot_tolerance_mm<0):
        raise ValueError("Specify a finite nonnegative pivot half-width with the diameter repair grid")
    if (type(pin_gain_refinements) is not int or not 0<=pin_gain_refinements<=4096
            or (pin_gain_refinements and pin_min_capacity_gain_n is None)):
        raise ValueError("Pin gain refinements require a capacity gain target and 0 to 4096 splits per span")
    if pin_min_capacity_gain_n is not None and (type(pin_min_capacity_gain_n) not in (float,int)
            or not math.isfinite(pin_min_capacity_gain_n) or pin_min_capacity_gain_n<0 or pin_overload_factor is None):
        raise ValueError("Minimum pin capacity gain requires a nonnegative finite value and overload factor")
    if pin_overload_factor is not None and (type(pin_overload_factor) not in (int,float) or
            not math.isfinite(pin_overload_factor) or pin_overload_factor<1 or pin_load_search_mm is None):
        raise ValueError("Pin overload factor must be finite, at least one, and supplied with a pin load search")
    if pin_capacity_width_n is not None and (type(pin_capacity_width_n) not in (int,float) or
            not math.isfinite(pin_capacity_width_n) or pin_capacity_width_n<=0 or pin_load_search_mm is None):
        raise ValueError("Pin capacity width requires positive finite newtons and a pin load search")
    if pin_range_margin_um is not None and (type(pin_range_margin_um) not in (int,float) or
            not math.isfinite(pin_range_margin_um) or pin_range_margin_um<0 or pin_load_search_mm is None):
        raise ValueError("Pin range margin requires finite nonnegative micrometers and a pin load search")
    if pin_shared_refinements is not None and (type(pin_shared_refinements) is not int or
            pin_shared_refinements<0 or pin_load_search_mm is None):
        raise ValueError("Shared refinements require a nonnegative integer budget and a pin load search")
    if type(pin_load_refinements) is not int or pin_load_refinements<0 or (pin_load_refinements and pin_load_search_mm is None):
        raise ValueError("Pin load refinements require a nonnegative integer budget and a load search")
    if pin_load_search_mm is not None and (pin_right_support_catalog is None or type(pin_load_search_mm) not in (int,float)
            or not math.isfinite(pin_load_search_mm) or pin_load_search_mm<=0):
        raise ValueError("Pin load search requires a positive finite half range in mm and a right support catalog")
    if pin_load_offsets_mm is not None and (pin_right_support_catalog is None or
            not isinstance(pin_load_offsets_mm,(list,tuple)) or not pin_load_offsets_mm or
            any(type(v) not in (int,float) or not math.isfinite(v) for v in pin_load_offsets_mm) or
            len(set(pin_load_offsets_mm))!=len(pin_load_offsets_mm)):
        raise ValueError("Pin load offsets require distinct finite signed distances and a right support catalog")
    if pin_left_support_shortfall is not None and (
            type(pin_left_support_shortfall) not in (int,float) or not math.isfinite(pin_left_support_shortfall) or
            not 0<=pin_left_support_shortfall<1 or pin_right_support_catalog is None):
        raise ValueError("Left support shortfall requires a fraction in [0,1) and a right support catalog")
    if pin_right_support_catalog is not None and (
            pin_load_reserve_n is None or not isinstance(pin_right_support_catalog,(list,tuple)) or not pin_right_support_catalog or
            any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in pin_right_support_catalog) or
            len(set(pin_right_support_catalog))!=len(pin_right_support_catalog)):
        raise ValueError("Right support catalog requires distinct positive finite N/mm ratings and a pin load reserve")
    if pin_right_support_shortfall is not None and (
            type(pin_right_support_shortfall) not in (int,float) or not math.isfinite(pin_right_support_shortfall) or
            not 0<=pin_right_support_shortfall<1 or pin_load_reserve_n is None):
        raise ValueError("Right support shortfall requires a fraction in [0,1) and a pin load reserve")
    if pin_load_reserve_n is not None and (
            type(pin_load_reserve_n) not in (float,int) or not math.isfinite(pin_load_reserve_n) or pin_load_reserve_n<0 or
            pin_span_drawing_mm is None or not isinstance(pin_support_stiffness_n_mm,(list,tuple))):
        raise ValueError("Pin load reserve requires nonnegative finite newtons, a span drawing and separate support stiffnesses")
    if size_pin_support_at_mm is not None and (
            pin_bending_limits is None or diameter_repair_reserve_mm is None or
            not isinstance(size_pin_support_at_mm,(tuple,list)) or len(size_pin_support_at_mm)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) for v in size_pin_support_at_mm) or
            not 0<=size_pin_support_at_mm[1]<size_pin_support_at_mm[0]):
        raise ValueError("Pin support sizing requires a positive span interval, nonnegative tolerance, bending limits and reserve repair")
    if pin_support_stiffness_n_mm is not None:
        pair = isinstance(pin_support_stiffness_n_mm,(list,tuple))
        values = pin_support_stiffness_n_mm if pair else [pin_support_stiffness_n_mm]
        if (pin_bending is None or (pair and len(values)!=2) or
                any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in values)):
            raise ValueError("Pin support stiffness requires one common value or a left/right pair in positive finite N/mm")
    if pin_span_drawing_mm is not None and (
            pin_bending_limits is None or diameter_repair_reserve_mm is None or
            not isinstance(pin_span_drawing_mm,(tuple,list)) or len(pin_span_drawing_mm)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) for v in pin_span_drawing_mm) or
            pin_span_drawing_mm[0]<=0 or pin_span_drawing_mm[1]<0):
        raise ValueError("Pin span drawing requires a positive step, nonnegative tolerance, bending limits and reserve repair")
    if pin_bending_limits is not None and (pin_bending is None or not isinstance(pin_bending_limits,(list,tuple)) or
            len(pin_bending_limits)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in pin_bending_limits)):
        raise ValueError("Supply nonnegative stress (MPa) and deflection (µm) limits with the pin bending study")
    if pin_range_margin_um is not None and (pin_bending_limits is None or pin_range_margin_um>pin_bending_limits[1]):
        raise ValueError("Pin range margin must fit within the specified displacement limit")
    if pin_bending is not None:
        if (diameter_repair_step_mm is None or pin_diameter_tolerance_mm is None or
                not isinstance(pin_bending,(list,tuple)) or len(pin_bending)!=3 or
                any(type(v) not in (int,float) or not math.isfinite(v) for v in pin_bending) or
                pin_bending[0]<0 or min(pin_bending[1:])<=0):
            raise ValueError("Pin bending needs load magnitude in N, positive support span in mm and modulus in GPa, a diameter grid and explicit pin tolerance")
    mate_offsets = (housing_axis_offset_mm,pin_axis_offset_mm)
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0) for v in mate_offsets):
        raise ValueError("Mating-axis offsets must be finite nonnegative radial bounds")
    angles = (housing_axis_tilt_deg,pin_axis_tilt_deg)
    has_window = mating_pivot_window_mm is not None
    if has_window and (not isinstance(mating_pivot_window_mm,(list,tuple)) or len(mating_pivot_window_mm)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) for v in mating_pivot_window_mm) or
            mating_pivot_window_mm[0]>mating_pivot_window_mm[1]):
        raise ValueError("Specify two ordered finite pivot mounting window coordinates")
    if size_mating_pivot_interval and (not has_window or any(v is None for v in angles)):
        raise ValueError("Pivot interval sizing requires a mounting window and both required tilt magnitudes")
    if shop_revision_caps_mm is not None and (shop_datum_grades_mm is None or
            not isinstance(shop_revision_caps_mm,(tuple,list)) or len(shop_revision_caps_mm)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in shop_revision_caps_mm)):
        raise ValueError("Specify finite nonnegative bracket and channel revision caps with offered datum grades")
    if shop_datum_grades_mm is not None and (pivot_channel_shop_tolerances_mm is None or
            not isinstance(shop_datum_grades_mm,(list,tuple)) or not shop_datum_grades_mm or
            any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in shop_datum_grades_mm)):
        raise ValueError("Supply finite nonnegative shop datum grades with a joint tolerance comparison")
    if size_shop_grid_origin_tolerance and pivot_channel_shop_tolerances_mm is None:
        raise ValueError("Grid datum tolerance sizing requires a joint shop tolerance comparison")
    if shop_grid_origin_tolerance_mm is not None and (pivot_channel_shop_tolerances_mm is None or
            type(shop_grid_origin_tolerance_mm) not in (int,float) or not math.isfinite(shop_grid_origin_tolerance_mm) or
            shop_grid_origin_tolerance_mm<0):
        raise ValueError("Specify nonnegative finite grid origin tolerance with a joint shop comparison")
    if shop_angular_headroom_deg is not None and (pivot_channel_shop_tolerances_mm is None or
            type(shop_angular_headroom_deg) not in (int,float) or not math.isfinite(shop_angular_headroom_deg) or
            shop_angular_headroom_deg<0):
        raise ValueError("Specify finite nonnegative angular headroom with a joint shop tolerance comparison")
    if size_shop_additional_margin and pivot_channel_shop_tolerances_mm is None:
        raise ValueError("Additional margin sizing requires a joint tolerance comparison")
    if shop_additional_service_margin_mm is not None and (
            pivot_channel_shop_tolerances_mm is None or type(shop_additional_service_margin_mm) not in (float,int) or
            not math.isfinite(shop_additional_service_margin_mm) or shop_additional_service_margin_mm<0):
        raise ValueError("A finite nonnegative additional service margin requires a joint tolerance comparison")
    if pivot_channel_shop_tolerances_mm is not None and (not isinstance(pivot_channel_shop_tolerances_mm,(list,tuple)) or
            not pivot_channel_shop_tolerances_mm or any(type(v) not in (int,float) or not math.isfinite(v) or v<0
                                                        for v in pivot_channel_shop_tolerances_mm)):
        raise ValueError("Supply nonempty finite nonnegative common channel tolerance options")
    if (size_shop_keepout_tolerances or pivot_channel_shop_tolerances_mm is not None) and (pivot_shop_tolerances_mm is None or not pivot_keepouts_mm):
        raise ValueError("Shop keep-out sizing requires shop tolerance options and at least one keep-out")
    if pivot_shop_tolerances_mm is not None:
        if (not isinstance(pivot_shop_tolerances_mm,(list,tuple)) or not pivot_shop_tolerances_mm or
                any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in pivot_shop_tolerances_mm)):
            raise ValueError("Supply a nonempty list of finite nonnegative shop tolerance half-widths")
        if pivot_grid_step_mm is None:
            raise ValueError("Shop tolerance selection requires a mounting grid")
    if size_pivot_location_tolerance and pivot_grid_step_mm is None:
        raise ValueError("Location tolerance sizing requires a mounting grid")
    if size_pivot_service_clearance and pivot_grid_step_mm is None:
        raise ValueError("Pivot service clearance sizing requires a mounting grid")
    if pivot_service_clearance_mm is not None and (
            type(pivot_service_clearance_mm) not in (int,float) or not math.isfinite(pivot_service_clearance_mm) or pivot_service_clearance_mm<0):
        raise ValueError("Pivot service clearance must be finite and nonnegative")
    if pivot_bracket_overhangs_mm is not None and (
            not isinstance(pivot_bracket_overhangs_mm,(list,tuple)) or len(pivot_bracket_overhangs_mm)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in pivot_bracket_overhangs_mm)):
        raise ValueError("Supply finite nonnegative left and right bracket overhangs")
    actual_overhangs = pivot_bracket_overhangs_mm
    if pivot_overhang_oversize_mm is not None:
        if (pivot_bracket_overhangs_mm is None or not isinstance(pivot_overhang_oversize_mm,(list,tuple)) or
                len(pivot_overhang_oversize_mm)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) or v<0
                                                         for v in pivot_overhang_oversize_mm)):
            raise ValueError("Specify nominal bracket overhangs and two finite nonnegative outward manufacturing allowances")
        actual_overhangs = [Fraction(str(v))+Fraction(str(extra))
                            for v,extra in zip(pivot_bracket_overhangs_mm,pivot_overhang_oversize_mm)]
        import sys
        if any(v>Fraction(sys.float_info.max) for v in actual_overhangs):
            raise ValueError("Maximum manufactured bracket overhang exceeds the representable range")
    if pivot_keepouts_mm is not None:
        if pivot_grid_step_mm is None or not isinstance(pivot_keepouts_mm,(list,tuple)):
            raise ValueError("Pivot keep-outs require a grid and a sequence of closed axial intervals")
        for pair in pivot_keepouts_mm:
            if (not isinstance(pair,(list,tuple)) or len(pair)!=2 or
                    any(type(v) not in (int,float) or not math.isfinite(v) for v in pair) or pair[0]>pair[1]):
                raise ValueError("Each pivot keep-out needs two ordered finite coordinates")
    physical_keepouts = pivot_keepouts_mm
    if pivot_keepout_tolerances_mm is not None:
        if (not pivot_keepouts_mm or not isinstance(pivot_keepout_tolerances_mm,(tuple,list)) or
                len(pivot_keepout_tolerances_mm)!=len(pivot_keepouts_mm) or
                any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in pivot_keepout_tolerances_mm)):
            raise ValueError("Supply one finite nonnegative location tolerance per keep-out, in input order")
        physical_keepouts = _swept_channels(pivot_keepouts_mm,pivot_keepout_tolerances_mm)
    placement = any(v is not None for v in (pivot_location_tolerance_mm,pivot_grid_step_mm,pivot_grid_origin_mm,pivot_bracket_overhangs_mm,pivot_service_clearance_mm))
    if placement:
        if not size_mating_pivot_interval:
            raise ValueError("Pivot placement requires sizing the mating pivot interval")
        if any(v is not None and (type(v) not in (float,int) or not math.isfinite(v))
               for v in (pivot_location_tolerance_mm,pivot_grid_step_mm,pivot_grid_origin_mm)):
            raise ValueError("Pivot placement dimensions must be finite")
        if (pivot_location_tolerance_mm or 0)<0 or (pivot_grid_step_mm is not None and pivot_grid_step_mm<=0):
            raise ValueError("Specify nonnegative pivot location tolerance and positive grid step")
        if pivot_grid_origin_mm is not None and pivot_grid_step_mm is None:
            raise ValueError("Pivot grid origin requires a grid step")
    tilted = has_window or size_mating_axis_tilts or any(v is not None for v in angles)
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<90) for v in angles):
        raise ValueError("Mating-axis tilt bounds must be finite degrees in [0,90)")
    if tilted != (mating_axis_pivot_x_mm is not None) or (tilted and
            (type(mating_axis_pivot_x_mm) not in (int,float) or not math.isfinite(mating_axis_pivot_x_mm))):
        raise ValueError("Specify a finite mating axis pivot X together with the tilt bounds")
    diam_tolerances = (housing_diameter_tolerance_mm,pin_diameter_tolerance_mm)
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0 or v>=d)
           for v,d in zip(diam_tolerances,(housing_bore_mm,pin_diameter_mm))):
        raise ValueError("Diameter tolerances must be finite nonnegative half-widths smaller than the nominal diameters")
    if size_end_relief and axial_stroke_mm is None:
        raise ValueError("End-stop relief sizing requires a specified axial stroke")
    plane_tolerances = (left_plane_tolerance_mm,right_plane_tolerance_mm)
    has_plane_tol = any(v is not None for v in plane_tolerances)
    if has_plane_tol and pocket_x_mm is None:
        raise ValueError("End-plane location tolerances require a pocket")
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0) for v in plane_tolerances):
        raise ValueError("End-plane location tolerances must be finite and nonnegative")
    cut_errors = (left_cut_error_mm,right_cut_error_mm)
    if any(v is not None for v in cut_errors) and relief_step_mm is None:
        raise ValueError("Machining uncertainty requires a relief increment")
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0) for v in cut_errors):
        raise ValueError("Machining uncertainty must be finite and nonnegative")
    caps = (max_left_relief_mm,max_right_relief_mm)
    if any(v is not None for v in caps) and relief_step_mm is None:
        raise ValueError("Relief caps require a relief step")
    if relief_step_mm is not None and (not size_end_relief or type(relief_step_mm) not in (float,int) or
                                     not math.isfinite(relief_step_mm) or relief_step_mm<=0):
        raise ValueError("Specify a positive finite relief step with end-stop sizing")
    if any(v is not None and (type(v) not in (int,float) or not math.isfinite(v) or v<0) for v in caps):
        raise ValueError("End relief limits must be finite and nonnegative")
    positioning = axial_step_mm is not None or axial_uncertainty_mm is not None or axial_stroke_mm is not None
    if axial_stroke_mm is not None and (
            not isinstance(axial_stroke_mm,(tuple,list)) or len(axial_stroke_mm)!=2 or
            any(type(v) not in (int,float) or not math.isfinite(v) for v in axial_stroke_mm) or axial_stroke_mm[0]>axial_stroke_mm[1]):
        raise ValueError("Supply two finite ordered stroke offsets in mm relative to the command")
    if axial_step_mm is not None and (type(axial_step_mm) not in (int,float) or not math.isfinite(axial_step_mm) or axial_step_mm<=0):
        raise ValueError("Axial step must be positive and finite")
    if axial_uncertainty_mm is not None and (type(axial_uncertainty_mm) not in (int,float) or not math.isfinite(axial_uncertainty_mm) or axial_uncertainty_mm<0):
        raise ValueError("Axial uncertainty must be nonnegative and finite")
    if pocket_x_mm is None and (end_clearance_mm is not None or positioning):
        raise ValueError("Axial positioning and end clearance require a pocket")
    if pocket_x_mm is not None:
        if (not isinstance(pocket_x_mm,(tuple,list)) or len(pocket_x_mm)!=2 or
                any(type(v) not in (int,float) or not math.isfinite(v) for v in pocket_x_mm) or pocket_x_mm[0]>=pocket_x_mm[1]):
            raise ValueError("Supply two ordered finite pocket end-plane coordinates in mm")
        if end_clearance_mm is None:
            end_clearance_mm = 0.
        if type(end_clearance_mm) not in (int,float) or not math.isfinite(end_clearance_mm) or end_clearance_mm<0:
            raise ValueError("Required end clearance must be finite and nonnegative")
    starts,ends = [],[]
    root = ET.parse(path).getroot()
    links = root.findall("link")
    if root.tag!="robot" or len(links)!=1 or root.find("joint") is not None:
        raise ValueError("Expected a standalone shaft link")
    collisions = links[0].findall("collision")
    if not collisions:
        raise ValueError("The shaft link has no collision boxes")
    inner,outer = math.inf,0.
    for collision in collisions:
        origin = collision.find("origin")
        box = collision.find("geometry/box")
        if origin is None or box is None or len(collision.find("geometry"))!=1:
            raise ValueError("Expected a posed box in each collision geometry")
        xyz = tuple(map(float,origin.get("xyz","").split()))
        rpy = tuple(map(float,origin.get("rpy","").split()))
        size = tuple(map(float,box.get("size","").split()))
        if (any(len(a)!=3 for a in (xyz,rpy,size)) or not all(map(math.isfinite,xyz+rpy+size))
                or min(size)<=0 or rpy[1:]!=(0.,0.)):
            raise ValueError("Expected finite positive boxes with longitudinal axes parallel to X")
        if pocket_x_mm is not None or tilted:
            center = Fraction(origin.get("xyz").split()[0])*1000
            half_length = Fraction(box.get("size").split()[0])*500
            starts.append(center-half_length)
            ends.append(center+half_length)
        # Transform the YZ center into the box frame. Nearest and farthest
        # radii on an axis-aligned rectangle follow from its two intervals.
        c,sine = math.cos(rpy[0]),math.sin(rpy[0])
        y = abs(xyz[1]*c+xyz[2]*sine)
        z = abs(-xyz[1]*sine+xyz[2]*c)
        inner = min(inner,math.hypot(max(0.,y-size[1]/2),max(0.,z-size[2]/2)))
        outer = max(outer,math.hypot(y+size[1]/2,z+size[2]/2))
    margins = dict(housing=housing_bore_mm/2-1000*outer-radial_clearance_mm,
                   pin=1000*inner-pin_diameter_mm/2-radial_clearance_mm)
    least = min(margins.values())
    report = dict(box_count=len(collisions),circumscribed_diameter_mm=2000*outer,open_diameter_mm=2000*inner,
                housing_bore_mm=housing_bore_mm,pin_diameter_mm=pin_diameter_mm,required_radial_clearance_mm=radial_clearance_mm,
                remaining_radial_margin_mm=margins,limiting_interfaces=[k for k,v in margins.items() if v==least],passes=least>=0)
    if pocket_x_mm is not None:
        left,right = (Fraction(str(v)) for v in pocket_x_mm)
        clearance = Fraction(str(end_clearance_mm))
        first,last = min(starts),max(ends)
        nominal_gaps = (first-left,right-last)
        tol_left,tol_right = (Fraction(str(v or 0)) for v in plane_tolerances)
        gaps = (nominal_gaps[0]-tol_left,nominal_gaps[1]-tol_right)
        low,high = clearance-gaps[0],gaps[1]-clearance
        feasible = low<=high
        nominal = low<=0<=high
        report["axial_pocket"] = dict(pocket_x_mm=list(pocket_x_mm),shaft_x_mm=[float(first),float(last)],
            required_end_clearance_mm=end_clearance_mm,left_gap_mm=float(gaps[0]),right_gap_mm=float(gaps[1]),
            left_margin_mm=float(gaps[0]-clearance),right_margin_mm=float(gaps[1]-clearance),
            translation_interval_exact_mm=[str(low),str(high)] if feasible else None,
            translation_interval_mm=[float(low),float(high)] if feasible else None,
            feasible=feasible,nominal_position_passes=nominal)
        if has_plane_tol:
            report["axial_pocket"]["plane_location"] = dict(
                left_tolerance_mm=float(tol_left),right_tolerance_mm=float(tol_right),
                worst_inward_plane_mm=[float(left+tol_left),float(right-tol_right)],
                nominal_gaps_mm=[float(v) for v in nominal_gaps],nominal_gaps_exact_mm=[str(v) for v in nominal_gaps],
                worst_inward_gaps_mm=[float(v) for v in gaps],worst_inward_gaps_exact_mm=[str(v) for v in gaps])
        if positioning:
            commands = _axial_positioning(low,high,axial_step_mm,axial_uncertainty_mm,axial_stroke_mm)
            report["axial_pocket"]["positioning"] = commands
            if size_end_relief:
                report["axial_pocket"]["relief_options"] = _end_stop_relief(low,high,axial_step_mm,axial_uncertainty_mm,axial_stroke_mm)
                if relief_step_mm is not None:
                    inputs = (low,high,axial_step_mm,axial_uncertainty_mm,axial_stroke_mm,relief_step_mm,caps)
                    if any(v is not None for v in cut_errors):
                        quantized = _toleranced_relief(*inputs,cut_errors)
                        quantized.update(left_cut_error_mm=left_cut_error_mm or 0.,right_cut_error_mm=right_cut_error_mm or 0.)
                    else:
                        quantized = _quantized_relief(*inputs)
                    quantized.update(step_mm=relief_step_mm,max_left_mm=caps[0],max_right_mm=caps[1])
                    report["axial_pocket"]["quantized_relief"] = quantized
    if tilted or any(v is not None for v in diam_tolerances+mate_offsets):
        htol,ptol = (Fraction(v or 0) for v in diam_tolerances)
        hoff,poff = (Fraction(v or 0) for v in mate_offsets)
        housing_drift,pin_drift = Fraction(0),Fraction(0)
        cos_pin = Fraction(1)
        if tilted:
            # Cover the zero command, every original feasible axial translation,
            # and the full stroke at each proposed command after machining.
            error = Fraction(str(axial_uncertainty_mm or 0))
            start,end = (Fraction(str(v)) for v in (axial_stroke_mm or (0,0)))
            positions = [start-error,end+error]
            pocket = report.get("axial_pocket",{})
            positions.extend(Fraction(v) for v in pocket.get("translation_interval_exact_mm") or ())
            alternatives = list(pocket.get("relief_options",{}).values())
            if pocket.get("quantized_relief",{}).get("feasible"):
                alternatives.append(pocket["quantized_relief"])
            for option in alternatives:
                x = Fraction(option["exact_mm"]["command"])
                positions.extend((x+start-error,x+end+error))
            xmin,xmax = min(starts)+min(positions),max(ends)+max(positions)
            pivot = Fraction(str(mating_axis_pivot_x_mm))
            lever = max(abs(xmin-pivot),abs(xmax-pivot))
            def drift(degrees,length=lever):
                if not degrees or not length:
                    return Fraction(0)
                return length*Fraction(math.nextafter(math.tan(math.radians(degrees)),math.inf))
            housing_drift,pin_drift = map(drift,angles)
            def cosine(degrees):
                return Fraction(math.nextafter(math.cos(math.radians(degrees)),0.)) if degrees else Fraction(1)
            cos_pin = cosine(pin_axis_tilt_deg)
            report["mating_axis_tilt"] = dict(pivot_x_mm=mating_axis_pivot_x_mm,
                housing_deg=housing_axis_tilt_deg or 0.,pin_deg=pin_axis_tilt_deg or 0.,
                swept_x_mm=[float(xmin),float(xmax)],maximum_axial_lever_mm=float(lever),
                housing_axis_drift_mm=float(housing_drift),pin_axis_drift_mm=float(pin_drift))
            if size_mating_axis_tilts or has_window:
                housing_gap = (Fraction(housing_bore_mm)-htol-Fraction(report["circumscribed_diameter_mm"]))/2
                open_radius = Fraction(report["open_diameter_mm"])/2
                pin_radius = (Fraction(pin_diameter_mm)+ptol)/2
                clearance = Fraction(radial_clearance_mm)
                def radial_margin(side,angle,length):
                    axis_drift = drift(angle,length)
                    if side=="housing":
                        return housing_gap-clearance-hoff-axis_drift
                    return open_radius-clearance-poff-axis_drift-pin_radius/cosine(angle)
                def size_at(length):
                    return {side:_largest_passing_tilt(lambda angle: radial_margin(side,angle,length))
                            for side in ("housing","pin")}
                report["mating_axis_tilt"]["sizing"] = size_at(lever)
                if has_window:
                    left,right = (Fraction(str(v)) for v in mating_pivot_window_mm)
                    midpoint = (xmin+xmax)/2
                    best = min(max(midpoint,left),right)
                    # Replay the reported coordinate using the same decimal input convention.
                    rounded = float(best)
                    nearby = (rounded,math.nextafter(rounded,-math.inf),math.nextafter(rounded,math.inf))
                    options = (Fraction(str(v)) for v in nearby if math.isfinite(v))
                    chosen = min((v for v in options if left<=v<=right),key=lambda v: abs(v-midpoint))
                    chosen_lever = max(abs(xmin-chosen),abs(xmax-chosen))
                    report["mating_axis_tilt"]["pivot_design"] = dict(
                        mounting_window_mm=list(mating_pivot_window_mm),swept_midpoint_x_mm=float(midpoint),
                        recommended_pivot_x_mm=float(chosen),maximum_axial_lever_mm=float(chosen_lever),
                        lever_reduction_mm=float(lever-chosen_lever),sizing=size_at(chosen_lever))
                    if size_mating_pivot_interval:
                        def reach(x):
                            return max(xmax-x,x-xmin)
                        sides = {
                            "housing":_pivot_window_interval(mating_pivot_window_mm,float(chosen),
                                lambda x: housing_gap-clearance-hoff-drift(angles[0],reach(x))),
                            "pin":_pivot_window_interval(mating_pivot_window_mm,float(chosen),
                                lambda x: open_radius-clearance-poff-drift(angles[1],reach(x))-pin_radius/cosine(angles[1]))}
                        blockers = [side for side,item in sides.items() if not item["feasible"]]
                        interval = None
                        if not blockers:
                            h,p = (item["interval_mm"] for item in sides.values())
                            interval = [max(h[0],p[0]),min(h[1],p[1])]
                        report["mating_axis_tilt"]["pivot_design"]["required_tilt_interval"] = dict(
                            feasible=not blockers,interval_mm=interval,blocking_interfaces=blockers,interfaces=sides)
                        if placement:
                            def place(tolerance,angle_sizing,service_sizing=False,channels=physical_keepouts,clearance=pivot_service_clearance_mm):
                                return _pivot_placement(interval,xmin,xmax,tolerance,pivot_grid_step_mm,pivot_grid_origin_mm,
                                    angle_sizing,channels,mating_pivot_window_mm,actual_overhangs,
                                    clearance,service_sizing)
                            placed = place(pivot_location_tolerance_mm,size_at,size_pivot_service_clearance)
                            if pivot_keepout_tolerances_mm is not None:
                                placed["grid"].update(nominal_keepouts_mm=[list(pair) for pair in pivot_keepouts_mm],
                                                      keepout_location_tolerances_mm=list(pivot_keepout_tolerances_mm))
                            if pivot_overhang_oversize_mm is not None:
                                placed["bracket"].update(nominal_overhangs_mm=list(pivot_bracket_overhangs_mm),
                                    manufacturing_oversize_mm=list(pivot_overhang_oversize_mm),
                                    maximum_overhangs_mm=[float(v) for v in actual_overhangs])
                            report["mating_axis_tilt"]["pivot_design"]["placement"] = placed
                            if pivot_shop_tolerances_mm is not None:
                                candidates = []
                                selected = None
                                for error in sorted(set(pivot_shop_tolerances_mm)):
                                    replay = place(error,lambda length: None)
                                    grid = replay["grid"]
                                    row = dict(tolerance_mm=error,status=replay["status"],available_count=grid["count"],
                                               recommended_x_mm=grid.get("recommended_x_mm"),
                                               recommended_index=grid.get("recommended_index"))
                                    candidates.append(row)
                                    if grid["count"]:
                                        selected = dict(row)
                                        chosen_x = Fraction(grid["recommended_x_exact_mm"])
                                if selected is not None:
                                    selected["service_gap_verification"] = _shop_gap_verification(chosen_x,
                                        selected["tolerance_mm"],mating_pivot_window_mm,actual_overhangs,
                                        physical_keepouts,pivot_service_clearance_mm,pivot_keepout_tolerances_mm)
                                    if size_shop_keepout_tolerances:
                                        selected["keepout_tolerance_sizing"] = _shop_channel_sizing(chosen_x,
                                            selected["tolerance_mm"],mating_pivot_window_mm,actual_overhangs,
                                            pivot_keepouts_mm,pivot_service_clearance_mm)
                                placed["shop_tolerance_selection"] = dict(selected=selected,candidates=candidates)
                            if pivot_channel_shop_tolerances_mm is not None:
                                from functools import lru_cache
                                @lru_cache(maxsize=None)
                                def alignment_at_lever(length):
                                    limits = size_at(length)
                                    data = {}
                                    for side,required_angle in zip(("housing","pin"),angles):
                                        maximum = limits[side]["maximum_supported_deg"]
                                        data[side] = dict(required_deg=required_angle,maximum_supported_deg=maximum,
                                                          headroom_deg=maximum-required_angle)
                                        requested = Fraction(required_angle)+Fraction(shop_angular_headroom_deg or 0)
                                        target = float(requested) if requested<90 else 90.
                                        if requested<90 and Fraction(target)<requested:
                                            target = math.nextafter(target,math.inf)
                                        if target<90:
                                            residual = radial_margin(side,target,length)
                                            data[side]["radial_fit_at_required_tilt"] = dict(
                                                evaluated_deg=target,total_axis_offset_mm=float(hoff if side=="housing" else poff),
                                                required_clearance_mm=float(clearance),available_clearance_mm=float(clearance+residual),
                                                remaining_margin_mm=float(residual),passes=residual>=0)
                                            data[side]["radial_fit_at_required_tilt"]["diameter_correction"] = _correct_mating_diameter(
                                                side,housing_bore_mm if side=="housing" else pin_diameter_mm,
                                                htol if side=="housing" else ptol,residual,cosine(target))
                                        else:
                                            data[side]["radial_fit_at_required_tilt"] = dict(evaluated_deg=target,passes=False,
                                                                                           remaining_margin_mm=None)
                                    least = min(item["headroom_deg"] for item in data.values())
                                    return dict(worst_lever_mm=float(length),worst_lever_exact_mm=str(length),interfaces=data,minimum_headroom_deg=least,
                                                limiting_interfaces=[side for side,item in data.items() if item["headroom_deg"]==least])
                                def alignment(x,shop):
                                    return alignment_at_lever(reach(x)+Fraction(str(shop)))
                                placed["joint_shop_tolerance_comparison"] = _shop_tolerance_pairs(
                                    pivot_shop_tolerances_mm,pivot_channel_shop_tolerances_mm,pivot_keepouts_mm,place,
                                    mating_pivot_window_mm,actual_overhangs,pivot_service_clearance_mm,alignment,size_shop_additional_margin,shop_angular_headroom_deg,shop_grid_origin_tolerance_mm,size_shop_grid_origin_tolerance,shop_datum_grades_mm,shop_revision_caps_mm)
                                if shop_additional_service_margin_mm is not None:
                                    base = Fraction(str(pivot_service_clearance_mm or 0))
                                    extra = Fraction(str(shop_additional_service_margin_mm))
                                    target = base+extra
                                    import sys
                                    if target>Fraction(sys.float_info.max):
                                        raise ValueError("Combined shop service clearance exceeds the representable range")
                                    comparison = _shop_tolerance_pairs(pivot_shop_tolerances_mm,pivot_channel_shop_tolerances_mm,
                                        pivot_keepouts_mm,place,mating_pivot_window_mm,actual_overhangs,target,alignment,
                                        size_shop_additional_margin,shop_angular_headroom_deg,shop_grid_origin_tolerance_mm,size_shop_grid_origin_tolerance,shop_datum_grades_mm,shop_revision_caps_mm)
                                    comparison.update(base_service_clearance_mm=float(base),
                                        additional_margin_mm=float(extra),total_required_clearance_mm=float(target))
                                    placed["joint_shop_tolerance_comparison"]["with_additional_margin"] = comparison
                            if size_pivot_location_tolerance:
                                def trial(tolerance):
                                    return place(tolerance,lambda length: None)
                                zero = trial(0.)
                                sizing = dict(zero_tolerance_status=zero["status"],maximum_tolerance_mm=None)
                                if zero["status"]=="feasible":
                                    limit,nxt = _last_passing_float(lambda t: trial(t)["status"]=="feasible",math.inf)
                                    witness = trial(limit)["grid"]
                                    sizing.update(maximum_tolerance_mm=limit,recommended_index=witness["recommended_index"],
                                        recommended_x_mm=witness["recommended_x_mm"],recommended_x_exact_mm=witness["recommended_x_exact_mm"],
                                        next_failing_mm=nxt if math.isfinite(nxt) else None,
                                        next_status=trial(nxt)["status"] if math.isfinite(nxt) else None)
                                placed["location_tolerance_sizing"] = sizing
        min_housing = Fraction(report["circumscribed_diameter_mm"])+2*(Fraction(radial_clearance_mm)+hoff+housing_drift)+htol
        max_pin = (Fraction(report["open_diameter_mm"])-2*(Fraction(radial_clearance_mm)+poff+pin_drift))*cos_pin-ptol
        worst = dict(housing=(Fraction(housing_bore_mm)-min_housing)/2,pin=(max_pin-Fraction(pin_diameter_mm))/(2*cos_pin))
        minimum = float(min_housing)
        if Fraction(minimum)<min_housing:
            minimum = math.nextafter(minimum,math.inf)
        maximum = float(max_pin)
        if Fraction(maximum)>max_pin:
            maximum = math.nextafter(maximum,-math.inf)
        report["diameter_fit"] = dict(housing_tolerance_mm=float(htol),pin_tolerance_mm=float(ptol),
            worst_housing_bore_mm=float(Fraction(housing_bore_mm)-htol),worst_pin_diameter_mm=float(Fraction(pin_diameter_mm)+ptol),
            nominal_margins_mm=margins,nominal_limiting_interfaces=[k for k,v in margins.items() if v==least],nominal_passes=least>=0,
            minimum_nominal_housing_bore_mm=minimum,maximum_nominal_pin_diameter_mm=maximum if maximum>ptol else None)
        if tilted:
            report["diameter_fit"]["corrections"] = {
                "housing":_correct_mating_diameter("housing",housing_bore_mm,htol,worst["housing"],cos_pin),
                "pin":_correct_mating_diameter("pin",pin_diameter_mm,ptol,worst["pin"],cos_pin)}
        if diameter_repair_step_mm is not None:
            step = Fraction(str(diameter_repair_step_mm))
            uncertainty = Fraction(str(diameter_pivot_tolerance_mm or 0))
            endpoints = sorted({pivot-uncertainty,pivot+uncertainty})
            diameters,reserved,end_margins = {},{},{}
            for side,nom,tol,angle,d0 in zip(("housing","pin"),(housing_bore_mm,pin_diameter_mm),
                                             (htol,ptol),angles,(housing_drift,pin_drift)):
                residuals = [worst[side]+d0-drift(angle,max(xmax-x,x-xmin)) for x in endpoints]
                end_margins[side] = residuals
                diameters[side] = _diameter_grid_repair(side,nom,tol,step,residuals,cos_pin)
                if diameter_repair_reserve_mm is not None:
                    extra = Fraction(diameter_repair_reserve_mm)
                    repair = _diameter_grid_repair(side,nom,tol,step,[r-extra for r in residuals],cos_pin,
                        registration_offset=hoff if side=="housing" else poff)
                    if repair["feasible"]:
                        repair["increments_above_baseline"] = repair["increments"]-diameters[side]["increments"]
                    reserved[side] = repair
            report["diameter_fit"]["shop_repair"] = dict(step_mm=diameter_repair_step_mm,pivot_endpoints_mm=list(map(float,endpoints)),
                feasible=all(d["feasible"] for d in diameters.values()),interfaces=diameters)
            if diameter_repair_reserve_mm is not None:
                report["diameter_fit"]["shop_repair"]["with_additional_reserve"] = dict(
                    additional_radial_reserve_mm=diameter_repair_reserve_mm,
                    total_required_clearance_mm=radial_clearance_mm+diameter_repair_reserve_mm,
                    feasible=all(d["feasible"] for d in reserved.values()),interfaces=reserved)
            if pin_bending is not None:
                bending = dict(center_load_n=pin_bending[0],support_span_mm=pin_bending[1],young_modulus_gpa=pin_bending[2],
                               diameter_tolerance_mm=pin_diameter_tolerance_mm,
                               original=_solid_pin_bending(pin_diameter_mm,pin_diameter_tolerance_mm,*pin_bending,limits=pin_bending_limits,
                                                          support_stiffness_n_mm=pin_support_stiffness_n_mm))
                for key,study in (("baseline_repair",diameters),("reserved_repair",reserved)):
                    if study:
                        pin = study["pin"]
                        bending[key] = (_solid_pin_bending(pin["diameter_mm"],pin_diameter_tolerance_mm,*pin_bending,limits=pin_bending_limits,
                                                          size_span=key=="reserved_repair",span_drawing=pin_span_drawing_mm,
                                                          support_stiffness_n_mm=pin_support_stiffness_n_mm)
                                        if pin["feasible"] else None)
                if size_pin_support_at_mm is not None:
                    nominal,tol = map(lambda x: Fraction(str(x)),size_pin_support_at_mm)
                    selected = reserved["pin"]
                    if selected["feasible"]:
                        installed = _installed_support_sizing(selected["diameter_mm"],ptol,pin_bending[0],pin_bending[2],
                                                              pin_bending_limits,nominal,tol)
                    else:
                        installed = dict(status="no_reserved_pin",feasible=False,sizing_assumption="equal_stiffness_replacement_pair",
                                         nominal_span_mm=float(nominal),installed_span_mm=[float(nominal-tol),float(nominal+tol)])
                    bending["installed_span_support_sizing"] = installed
                if pin_bending_limits is not None:
                    bending["reserve_capacity"] = _bending_limited_reserve(pin_diameter_mm,housing_bore_mm,ptol,htol,
                        step,end_margins,cos_pin,pin_bending,pin_bending_limits,pin_support_stiffness_n_mm)
                    if isinstance(pin_support_stiffness_n_mm,(tuple,list)):
                        bending["full_span_reserve_capacity"] = _bending_limited_reserve(
                            pin_diameter_mm,housing_bore_mm,ptol,htol,step,end_margins,cos_pin,
                            pin_bending,pin_bending_limits,pin_support_stiffness_n_mm,full_span=True)
                        if pin_span_drawing_mm is not None:
                            bending["installed_span_full_span_reserve_capacity"] = _installed_span_reserve(
                                pin_diameter_mm,housing_bore_mm,ptol,htol,step,end_margins,cos_pin,
                                pin_bending,pin_bending_limits,pin_support_stiffness_n_mm,pin_span_drawing_mm[1])
                            bending["requested_reserve_design"] = _requested_reserve_design(
                                reserved,bending["reserved_repair"],endpoints,diameter_repair_reserve_mm,
                                ptol,pin_bending,pin_bending_limits,pin_support_stiffness_n_mm,pin_span_drawing_mm)
                            if pin_load_reserve_n is not None:
                                import sys
                                if Fraction(pin_bending[0])+Fraction(pin_load_reserve_n)>Fraction(sys.float_info.max):
                                    raise ValueError("Design load plus pin load reserve exceeds the finite load range")
                                bending["load_reserved_design"] = _requested_reserve_design(
                                    reserved,bending["reserved_repair"],endpoints,diameter_repair_reserve_mm,
                                    ptol,pin_bending,pin_bending_limits,pin_support_stiffness_n_mm,pin_span_drawing_mm,
                                    extra_load=pin_load_reserve_n)
                                baseline = bending["requested_reserve_design"]
                                if baseline["feasible"]:
                                    nominal = baseline["spacing_grid_index"]*Fraction(str(pin_span_drawing_mm[0]))
                                    bending["load_reserved_support_design"] = _installed_support_sizing(
                                        baseline["nominal_pin_mm"],ptol,bending["load_reserved_design"]["qualification_load_n"],
                                        pin_bending[2],pin_bending_limits,nominal,Fraction(str(pin_span_drawing_mm[1])))
                                    bending["load_reserved_right_support_design"] = _installed_right_support_sizing(
                                        baseline["nominal_pin_mm"],ptol,bending["load_reserved_design"]["qualification_load_n"],
                                        pin_bending[2],pin_bending_limits,nominal,Fraction(str(pin_span_drawing_mm[1])),
                                        pin_support_stiffness_n_mm,pin_right_support_shortfall,pin_right_support_catalog,pin_left_support_shortfall,pin_load_offsets_mm,pin_load_search_mm,pin_load_refinements,pin_shared_refinements,pin_range_margin_um,pin_capacity_width_n,pin_overload_factor)
                                    cat = bending["load_reserved_right_support_design"].get("catalog",{})
                                    repaired_drawings = {}
                                    for repair in cat.get("overload_selection",{}).get("replacements_for_failed_grades",[]):
                                        witness = repair["failed_grade_witness_comparison"]
                                        sizing = witness.get("local_stress_diameter_sizing",{})
                                        if sizing.get("minimum_nominal_mm") is not None:
                                            support = Fraction(repair["failed_nominal_n_mm"])*(1-Fraction(str(pin_right_support_shortfall or 0)))
                                            left = Fraction(pin_support_stiffness_n_mm[0])*(1-Fraction(str(pin_left_support_shortfall or 0)))
                                            tol = Fraction(str(pin_span_drawing_mm[1]))
                                            sizing["shop_grid_replay"] = _rounded_pin_replay(
                                                sizing["minimum_nominal_mm"],pin_diameter_mm,step,ptol,end_margins["pin"],
                                                cos_pin,diameter_repair_reserve_mm,endpoints,Fraction(witness["load_exact_n"]),
                                                pin_bending[2],(pin_bending_limits[0],Fraction(pin_bending_limits[1])-Fraction(pin_range_margin_um or 0)),
                                                (nominal-tol,nominal+tol),pin_load_search_mm,(left,support))
                                            replay = sizing["shop_grid_replay"]
                                            correction = replay["symmetric_pin_tolerance_repair"]
                                            if correction and correction["drawing_tolerance_mm"] is not None:
                                                key = (replay["nominal_diameter_mm"],correction["drawing_tolerance_mm"])
                                                _, evaluated = repaired_drawings.setdefault(key,(correction["pin_clearance_margins_mm"],{}))
                                                evaluated[repair["failed_nominal_n_mm"]] = correction["span_checks"]
                                    if repaired_drawings:
                                        cat["repaired_pin_comparisons"] = _compare_repaired_pins(
                                            repaired_drawings,pin_right_support_catalog,Fraction(witness["load_exact_n"]),
                                            pin_bending[2],(pin_bending_limits[0],Fraction(pin_bending_limits[1])-Fraction(pin_range_margin_um or 0)),
                                            (nominal-tol,nominal+tol),pin_load_search_mm,left,1-Fraction(str(pin_right_support_shortfall or 0)),pin_min_capacity_gain_n,pin_gain_refinements)
                                else:
                                    bending["load_reserved_right_support_design"] = dict(
                                        feasible=False,status="no_baseline_design",rejection_reasons=baseline["rejection_reasons"])
                                    bending["load_reserved_support_design"] = dict(
                                        feasible=False,status="no_baseline_design",rejection_reasons=baseline["rejection_reasons"])
                report["diameter_fit"]["shop_repair"]["solid_pin_bending"] = bending
        if any(v is not None for v in mate_offsets):
            report["diameter_fit"]["mating_axis_offset_bounds_mm"] = dict(housing=float(hoff),pin=float(poff))
            report["diameter_fit"]["concentric_worst_diameter_margins_mm"] = dict(
                housing=float((Fraction(housing_bore_mm)-htol-Fraction(report["circumscribed_diameter_mm"]))/2-Fraction(radial_clearance_mm)),
                pin=float((Fraction(report["open_diameter_mm"])-Fraction(pin_diameter_mm)-ptol)/2-Fraction(radial_clearance_mm)))
        report["remaining_radial_margin_mm"] = {k:float(v) for k,v in worst.items()}
        report["limiting_interfaces"] = [k for k,v in worst.items() if v==min(worst.values())]
        report["passes"] = min(worst.values())>=0
    if pocket_x_mm is not None:
        radial_pass = report["radial_passes"] = report["passes"]
        pocket = report["axial_pocket"]
        position = pocket.get("positioning",{})
        report["passes"] = radial_pass and position.get("zero_command_passes",pocket["nominal_position_passes"])
        report["combined_fit_after_axial_translation"] = radial_pass and position.get("feasible",pocket["feasible"])
        if size_end_relief:
            report["combined_fit_after_recommended_relief"] = radial_pass and pocket.get("quantized_relief",{}).get("feasible",True)
    return report


def audit_step(path, blank):
    """Read one annular solid and check its two open ends, axial extent and volume."""
    import build123d as cad

    shape = cad.import_step(path)
    if not shape.is_valid or len(shape.solids())!=1:
        raise ValueError("Expected one valid solid")
    faces = shape.faces()
    ends = [f for f in faces if f.geom_type==cad.GeomType.PLANE]
    if len(faces)!=4 or len(ends)!=2 or sum(f.geom_type==cad.GeomType.CYLINDER for f in faces)!=2:
        raise ValueError("Expected two annular end faces and two cylindrical walls")
    radii = [blank.bore_mm/2,blank.od_mm/2]
    for end,x in zip(sorted(ends,key=lambda f:f.center().X),(0.,blank.length_mm),strict=True):
        edges = end.edges()
        if len(edges)!=2 or any(edge.geom_type!=cad.GeomType.CIRCLE for edge in edges):
            raise ValueError("An end face lacks the open circular bore")
        for edge,r in zip(sorted(edges,key=lambda e:e.radius),radii,strict=True):
            center = edge.arc_center
            if any(abs(a-b)>1e-6 for a,b in zip((center.X,center.Y,center.Z,edge.radius),(x,0.,0.,r),strict=True)):
                raise ValueError("End dimensions or center differ from selected shaft")
    box = shape.bounding_box().size
    volume = math.pi/4*(blank.od_mm**2-blank.bore_mm**2)*blank.length_mm
    if any(abs(a-b)>1e-6 for a,b in zip((box.X,box.Y,box.Z),(blank.length_mm,blank.od_mm,blank.od_mm),strict=True)):
        raise ValueError("STEP bounding dimensions differ from selected shaft")
    if not math.isclose(shape.volume,volume,rel_tol=1e-9):
        raise ValueError("STEP volume differs from the nominal annulus")
    return shape.volume


def export_shaft_step(data, destination):
    """Publish the STEP only after successful round-trip readback."""
    from tempfile import TemporaryDirectory
    import build123d as cad

    blank = selected_shaft(data)
    annulus = cad.Plane.YZ*(cad.Circle(blank.od_mm/2)-cad.Circle(blank.bore_mm/2))
    part = cad.extrude(annulus,amount=blank.length_mm)
    part.label = "Transfer shaft blank"
    with TemporaryDirectory(dir=destination.parent) as directory:
        stage = Path(directory)/"transfer-shaft.step"
        if not cad.export_step(part,stage,timestamp="2000-01-01T00:00:00"):
            raise ValueError("STEP export failed")
        # Normalize trailing padding emitted by Open CASCADE.
        stage.write_text("".join(line.rstrip()+"\n" for line in stage.read_text().splitlines()))
        volume = audit_step(stage,blank)
        stage.replace(destination)
    return volume


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--output",type=Path,help="SVG destination")
    mode.add_argument("--step",type=Path,help="Export and verify nominal STEP instead of SVG")
    mode.add_argument("--urdf",type=Path,help="Export a single inertial link in SI units")
    mode.add_argument("--visual-urdf",type=Path,help="Export a visual URDF and adjacent bore-preserving OBJ in metres")
    mode.add_argument("--collision-urdf",type=Path,help="Export an annular box-compound collision link and reference the visual OBJ")
    parser.add_argument("--max-diametral-error-um",type=float,help="Maximum OD growth and bore loss in µm for collision boxes")
    parser.add_argument("--manufacturing-envelope",action="store_true",help="Use maximum OD and minimum bore for collision only")
    parser.add_argument("--center-offset-um",type=float,help="Bound on rigid transverse centerline translation (radial µm)")
    parser.add_argument("--midpoint-tilt-deg",type=float,help="Maximum rigid shaft-axis tilt about its midpoint (degrees)")
    parser.add_argument("--static-bow",action="store_true",help="Include the live 105 N transfer study centerline and section rotation bounds")
    mode.add_argument("--check-collision-fit",type=Path,help="Read an emitted URDF and report concentric radial fit as JSON")
    parser.add_argument("--housing-bore-mm",type=float)
    parser.add_argument("--pin-diameter-mm",type=float)
    parser.add_argument("--radial-clearance-mm",type=float)
    parser.add_argument("--pocket-x-mm",type=float,nargs=2,metavar=("LEFT","RIGHT"),help="Pocket plane coordinates along link X in mm")
    parser.add_argument("--end-clearance-mm",type=float,help="Required clearance at each pocket end")
    parser.add_argument("--axial-step-mm",type=float,help="Optional zero-origin signed command grid step")
    parser.add_argument("--axial-uncertainty-mm",type=float,help="Symmetric error bound on actual axial position")
    parser.add_argument("--axial-stroke-mm",type=float,nargs=2,metavar=("MIN","MAX"),help="Signed stroke offsets relative to the axial command in mm")
    parser.add_argument("--size-end-relief",action="store_true",help="Size left-only, right-only and minimum-total outward end-stop adjustments")
    parser.add_argument("--relief-step-mm",type=float,help="Outward end-stop machining increment")
    parser.add_argument("--max-left-relief-mm",type=float,help="Optional left outward machining cap")
    parser.add_argument("--max-right-relief-mm",type=float,help="Optional right outward machining cap")
    parser.add_argument("--left-cut-error-mm",type=float,help="Symmetric actual relief error for a nonzero left cut")
    parser.add_argument("--right-cut-error-mm",type=float,help="Symmetric actual relief error for a nonzero right cut")
    parser.add_argument("--left-plane-tolerance-mm",type=float,help="Symmetric left pocket plane location tolerance")
    parser.add_argument("--right-plane-tolerance-mm",type=float,help="Symmetric right pocket plane location tolerance")
    parser.add_argument("--housing-diameter-tolerance-mm",type=float,help="Symmetric housing bore diameter half-width in mm")
    parser.add_argument("--pin-diameter-tolerance-mm",type=float,help="Symmetric pin diameter half-width in mm")
    parser.add_argument("--housing-axis-offset-mm",type=float,help="Independent housing-axis radial offset from the URDF link datum")
    parser.add_argument("--pin-axis-offset-mm",type=float,help="Independent pin-axis radial offset from the URDF link datum")
    parser.add_argument("--housing-axis-tilt-deg",type=float)
    parser.add_argument("--pin-axis-tilt-deg",type=float)
    parser.add_argument("--mating-axis-pivot-x-mm",type=float,help="Common X datum for independently tilted mating axes")
    parser.add_argument("--size-mating-axis-tilts",action="store_true",help="Size both independent tilt limits at the specified pivot")
    parser.add_argument("--mating-pivot-window-mm",nargs=2,type=float,metavar=("LEFT","RIGHT"),help="Compare the supplied pivot to the best common pivot in this axial mounting window")
    parser.add_argument("--size-mating-pivot-interval",action="store_true",help="Find common mounting coordinates meeting both supplied mating tilt requirements")
    parser.add_argument("--pivot-location-tolerance-mm",type=float,help="Symmetric axial mounting error about the nominal pivot")
    parser.add_argument("--pivot-grid-step-mm",type=float,help="Spacing of available nominal pivot positions")
    parser.add_argument("--pivot-grid-origin-mm",type=float,help="Coordinate of grid index zero (default 0)")
    parser.add_argument("--pivot-keepout-mm",dest="pivot_keepouts_mm",type=float,nargs=2,action="append",
                        metavar=("LEFT","RIGHT"),help="Closed axial keep-out for actual pivot locations, repeat per exclusion")
    parser.add_argument("--pivot-bracket-overhangs-mm",type=float,nargs=2,metavar=("LEFT","RIGHT"),
                        help="Bracket extent toward decreasing and increasing X from the pivot")
    parser.add_argument("--pivot-service-clearance-mm",type=float,help="Minimum physical gap to both mounting window ends and every keep-out")
    parser.add_argument("--size-pivot-service-clearance",action="store_true",help="Maximize bracket clearance on the specified mounting grid")
    parser.add_argument("--size-pivot-location-tolerance",action="store_true",help="Size maximum symmetric axial mounting error at the required service clearance")
    parser.add_argument("--pivot-shop-tolerances-mm",nargs="+",type=float,help="Available symmetric mounting tolerance half-widths in mm")
    parser.add_argument("--pivot-overhang-oversize-mm",type=float,nargs=2,metavar=("LEFT","RIGHT"),
                        help="Independent outward manufacturing allowances beyond nominal bracket overhangs")
    parser.add_argument("--pivot-keepout-tolerances-mm",type=float,nargs="+",help="Independent symmetric location half-width for each keep-out, in input order")
    parser.add_argument("--size-shop-keepout-tolerances",action="store_true",help="Size independent channel location half-widths at the selected shop mount")
    parser.add_argument("--pivot-channel-shop-tolerances-mm",nargs="+",type=float,help="Compare each common channel half-width with every shop mounting tolerance")
    parser.add_argument("--shop-additional-service-margin-mm",type=float,help="Re-evaluate all offered tolerance pairs at an additional service margin")
    parser.add_argument("--size-shop-additional-margin",action="store_true",help="Find the maximum additional service clearance over all mounts for each offered tolerance pair")
    parser.add_argument("--shop-angular-headroom-deg",type=float,help="Require additional tilt capacity at each mating interface on service-qualified mounts")
    parser.add_argument("--shop-grid-origin-tolerance-mm",type=float,help="Independent axial datum error half-width in joint shop comparisons")
    parser.add_argument("--size-shop-grid-origin-tolerance",action="store_true",help="Size each pair's total grid datum tolerance over all mounts at the specified service and angular requirements")
    parser.add_argument("--shop-datum-grades-mm",nargs="+",type=float,help="Compare available symmetric datum tolerance grades with bracket and channel options")
    parser.add_argument("--shop-revision-caps-mm",nargs=2,type=float,metavar=("BRACKET","CHANNEL"),
                        help="Maximum allowed tightening of each drawing half-width during grade recovery")
    parser.add_argument("--diameter-repair-step-mm",type=float,help="Whole nominal diameter change increment for both mating parts")
    parser.add_argument("--diameter-pivot-tolerance-mm",type=float,help="Symmetric pivot location tolerance for diameter repair")
    parser.add_argument("--diameter-repair-reserve-mm",type=float,help="Compare additional radial reserve to the existing required clearance on the same diameter grid")
    parser.add_argument("--pin-bending",type=float,nargs=3,metavar=("LOAD_N","SPAN_MM","E_GPA"),
                        help="Solid mating pin with simply supported ends and a central transverse load")
    parser.add_argument("--pin-bending-limits",type=float,nargs=2,metavar=("STRESS_MPA","DEFLECTION_UM"),
                        help="Maximum permissible bending stress and midspan deflection for the pin load case")
    parser.add_argument("--pin-span-drawing-mm",type=float,nargs=2,metavar=("STEP","TOLERANCE"),
                        help="Size reserve-repaired pin support spacing with a zero-origin grid and symmetric installation tolerance")
    parser.add_argument("--pin-support-stiffness-n-mm",type=float,nargs="+",metavar="K",
                        help="Vertical support stiffness in N/mm, one common value or two values in left/right order")
    parser.add_argument("--size-pin-support-at-mm",type=float,nargs=2,metavar=("SPAN","TOLERANCE"),
                        help="Size equal per-end pin support stiffness at the specified nominal span and symmetric tolerance")
    parser.add_argument("--pin-load-reserve-n",type=float,
                        help="Size spacing for additional static pin load above the stated design load")
    parser.add_argument("--pin-right-support-shortfall",type=float,
                        help="Maximum fractional supplier shortfall below nominal replacement right support stiffness")
    parser.add_argument("--pin-right-support-catalog",type=float,nargs="+",metavar="K_N_MM",
                        help="Available nominal replacement right support stiffnesses in N/mm")
    parser.add_argument("--pin-left-support-shortfall",type=float,
                        help="Maximum fractional shortfall of the retained left support for catalog screening")
    parser.add_argument("--pin-load-offsets-mm",type=float,nargs="+",metavar="SIGNED_MM",
                        help="Check discrete point loads displaced from installed midspan, positive toward the right")
    parser.add_argument("--pin-load-search-mm",type=float,metavar="HALF_RANGE",
                        help="Bound static displacement over a symmetric range of point-load positions about midspan")
    parser.add_argument("--pin-load-refinements",type=int,default=0,metavar="N",
                        help="Maximum additional interval bisections per catalog grade and installed span")
    parser.add_argument("--pin-shared-refinements",type=int,metavar="N",
                        help="Total extra bisections across grades and spans to establish the lowest qualifying grade")
    parser.add_argument("--pin-range-margin-um",type=float,metavar="UM",
                        help="Required displacement margin below the ceiling for continuous load-position screening")
    parser.add_argument("--pin-capacity-width-n",type=float,metavar="N",
                        help="Target maximum load-capacity bracket width for a passing position-range search")
    parser.add_argument("--pin-gain-refinements",type=int,default=0,help="Additional split budget per span for ambiguous repaired-pin gain comparisons")
    parser.add_argument("--pin-min-capacity-gain-n",type=float,help="Required capacity gain above the lowest verified support grade on a repaired drawing")
    parser.add_argument("--pin-overload-factor",type=float,metavar="FACTOR",
                        help="Screen a multiplier of the catalog qualification load against continuous-position capacity bounds")
    args = parser.parse_args()
    if args.pin_support_stiffness_n_mm is not None and len(args.pin_support_stiffness_n_mm)==1:
        args.pin_support_stiffness_n_mm = args.pin_support_stiffness_n_mm[0]
    if (args.pin_gain_refinements or args.pin_min_capacity_gain_n is not None or args.pin_overload_factor is not None or args.pin_capacity_width_n is not None or args.pin_range_margin_um is not None or args.pin_shared_refinements is not None or args.pin_load_refinements or args.pin_load_search_mm is not None or args.pin_load_offsets_mm is not None or args.pin_left_support_shortfall is not None or args.pin_right_support_catalog is not None or args.pin_right_support_shortfall is not None or args.pin_load_reserve_n is not None or args.size_pin_support_at_mm is not None or args.pin_support_stiffness_n_mm is not None or args.pin_span_drawing_mm is not None or args.pin_bending_limits is not None or args.pin_bending is not None or args.diameter_repair_reserve_mm is not None or args.diameter_repair_step_mm is not None or args.diameter_pivot_tolerance_mm is not None) and not args.check_collision_fit:
        parser.error("Diameter repair options require --check-collision-fit")
    if (args.shop_revision_caps_mm is not None or args.shop_datum_grades_mm is not None or args.size_shop_grid_origin_tolerance or args.shop_grid_origin_tolerance_mm is not None or args.shop_angular_headroom_deg is not None or args.size_shop_additional_margin or args.shop_additional_service_margin_mm is not None or args.pivot_channel_shop_tolerances_mm is not None or args.size_shop_keepout_tolerances or args.pivot_shop_tolerances_mm is not None or args.size_pivot_location_tolerance or args.size_pivot_service_clearance or any(v is not None for v in (args.pivot_location_tolerance_mm,args.pivot_grid_step_mm,args.pivot_grid_origin_mm,args.pivot_keepout_tolerances_mm,args.pivot_keepouts_mm,args.pivot_bracket_overhangs_mm,args.pivot_service_clearance_mm,args.pivot_overhang_oversize_mm)) or args.size_mating_pivot_interval or args.mating_pivot_window_mm is not None or args.size_mating_axis_tilts or any(v is not None for v in (args.housing_axis_tilt_deg,args.pin_axis_tilt_deg,args.mating_axis_pivot_x_mm))) and not args.check_collision_fit:
        parser.error("Mating-axis tilt requires --check-collision-fit")
    if (args.housing_axis_offset_mm is not None or args.pin_axis_offset_mm is not None) and not args.check_collision_fit:
        parser.error("Mating-axis offsets require --check-collision-fit")
    if (args.housing_diameter_tolerance_mm is not None or args.pin_diameter_tolerance_mm is not None) and not args.check_collision_fit:
        parser.error("Diameter tolerances require --check-collision-fit")
    if (args.left_plane_tolerance_mm is not None or args.right_plane_tolerance_mm is not None) and args.pocket_x_mm is None:
        parser.error("Plane location tolerances require --pocket-x-mm")
    if (args.left_cut_error_mm is not None or args.right_cut_error_mm is not None) and args.relief_step_mm is None:
        parser.error("Machining uncertainty requires --relief-step-mm")
    if any(v is not None for v in (args.relief_step_mm,args.max_left_relief_mm,args.max_right_relief_mm)) and not args.size_end_relief:
        parser.error("Machining options require --size-end-relief")
    if args.size_end_relief and args.axial_stroke_mm is None:
        parser.error("--size-end-relief requires --axial-stroke-mm")
    if (args.axial_step_mm is not None or args.axial_uncertainty_mm is not None or args.axial_stroke_mm is not None) and args.pocket_x_mm is None:
        parser.error("Axial command settings require --pocket-x-mm")
    if args.end_clearance_mm is not None and args.pocket_x_mm is None:
        parser.error("--end-clearance-mm requires --pocket-x-mm")
    if args.check_collision_fit and (args.housing_bore_mm is None or args.pin_diameter_mm is None):
        parser.error("--check-collision-fit requires --housing-bore-mm and --pin-diameter-mm")
    if not args.check_collision_fit and any(v is not None for v in (args.housing_bore_mm,args.pin_diameter_mm,args.radial_clearance_mm,args.pocket_x_mm,args.end_clearance_mm)):
        parser.error("Fit dimensions require --check-collision-fit")
    if args.static_bow and args.collision_urdf is None:
        parser.error("--static-bow requires --collision-urdf")
    if args.midpoint_tilt_deg is not None and args.collision_urdf is None:
        parser.error("--midpoint-tilt-deg requires --collision-urdf")
    if args.center_offset_um is not None and args.collision_urdf is None:
        parser.error("--center-offset-um requires --collision-urdf")
    if args.manufacturing_envelope and args.collision_urdf is None:
        parser.error("--manufacturing-envelope requires --collision-urdf")
    if args.max_diametral_error_um is not None and args.collision_urdf is None:
        parser.error("--max-diametral-error-um requires --collision-urdf")
    if args.check_collision_fit:
        import json
        print(json.dumps(check_collision_fit(args.check_collision_fit,args.housing_bore_mm,args.pin_diameter_mm,
                                             args.radial_clearance_mm or 0.,pocket_x_mm=args.pocket_x_mm,
                                             end_clearance_mm=args.end_clearance_mm,axial_step_mm=args.axial_step_mm,
                                             axial_uncertainty_mm=args.axial_uncertainty_mm,axial_stroke_mm=args.axial_stroke_mm,
                                             size_end_relief=args.size_end_relief,relief_step_mm=args.relief_step_mm,
                                             max_left_relief_mm=args.max_left_relief_mm,max_right_relief_mm=args.max_right_relief_mm,
                                             left_cut_error_mm=args.left_cut_error_mm,right_cut_error_mm=args.right_cut_error_mm,
                                             left_plane_tolerance_mm=args.left_plane_tolerance_mm,
                                             right_plane_tolerance_mm=args.right_plane_tolerance_mm,
                                             housing_diameter_tolerance_mm=args.housing_diameter_tolerance_mm,
                                             pin_diameter_tolerance_mm=args.pin_diameter_tolerance_mm,
                                             housing_axis_offset_mm=args.housing_axis_offset_mm,pin_axis_offset_mm=args.pin_axis_offset_mm,
                                             housing_axis_tilt_deg=args.housing_axis_tilt_deg,pin_axis_tilt_deg=args.pin_axis_tilt_deg,
                                             mating_axis_pivot_x_mm=args.mating_axis_pivot_x_mm,size_mating_axis_tilts=args.size_mating_axis_tilts,
                                             mating_pivot_window_mm=args.mating_pivot_window_mm,size_mating_pivot_interval=args.size_mating_pivot_interval,
                                             pivot_location_tolerance_mm=args.pivot_location_tolerance_mm,pivot_grid_step_mm=args.pivot_grid_step_mm,
                                             pivot_grid_origin_mm=args.pivot_grid_origin_mm,pivot_keepouts_mm=args.pivot_keepouts_mm,pivot_keepout_tolerances_mm=args.pivot_keepout_tolerances_mm,
                                             pivot_bracket_overhangs_mm=args.pivot_bracket_overhangs_mm,pivot_overhang_oversize_mm=args.pivot_overhang_oversize_mm,
                                             pivot_service_clearance_mm=args.pivot_service_clearance_mm,size_pivot_service_clearance=args.size_pivot_service_clearance,
                                             size_pivot_location_tolerance=args.size_pivot_location_tolerance,
                                             pivot_shop_tolerances_mm=args.pivot_shop_tolerances_mm,size_shop_keepout_tolerances=args.size_shop_keepout_tolerances,
                                             pivot_channel_shop_tolerances_mm=args.pivot_channel_shop_tolerances_mm,
                                             shop_additional_service_margin_mm=args.shop_additional_service_margin_mm,
                                             size_shop_additional_margin=args.size_shop_additional_margin,
                                             shop_angular_headroom_deg=args.shop_angular_headroom_deg,shop_grid_origin_tolerance_mm=args.shop_grid_origin_tolerance_mm,
                                             size_shop_grid_origin_tolerance=args.size_shop_grid_origin_tolerance,shop_datum_grades_mm=args.shop_datum_grades_mm,shop_revision_caps_mm=args.shop_revision_caps_mm,diameter_repair_step_mm=args.diameter_repair_step_mm,
                                             diameter_pivot_tolerance_mm=args.diameter_pivot_tolerance_mm,diameter_repair_reserve_mm=args.diameter_repair_reserve_mm,pin_bending=args.pin_bending,pin_bending_limits=args.pin_bending_limits,pin_span_drawing_mm=args.pin_span_drawing_mm,pin_support_stiffness_n_mm=args.pin_support_stiffness_n_mm,size_pin_support_at_mm=args.size_pin_support_at_mm,pin_load_reserve_n=args.pin_load_reserve_n,pin_right_support_shortfall=args.pin_right_support_shortfall,pin_right_support_catalog=args.pin_right_support_catalog,pin_left_support_shortfall=args.pin_left_support_shortfall,pin_load_offsets_mm=args.pin_load_offsets_mm,pin_load_search_mm=args.pin_load_search_mm,pin_load_refinements=args.pin_load_refinements,pin_shared_refinements=args.pin_shared_refinements,pin_range_margin_um=args.pin_range_margin_um,pin_capacity_width_n=args.pin_capacity_width_n,pin_overload_factor=args.pin_overload_factor,pin_min_capacity_gain_n=args.pin_min_capacity_gain_n,pin_gain_refinements=args.pin_gain_refinements),indent=2,allow_nan=False))
    elif args.collision_urdf:
        export_collision_urdf(root/"docs/physical_ai",args.collision_urdf,max_error_um=args.max_diametral_error_um,
                              manufacturing_envelope=args.manufacturing_envelope,center_offset_um=args.center_offset_um or 0.,
                              tilt_deg=args.midpoint_tilt_deg or 0.,static_bow=args.static_bow)
    elif args.visual_urdf:
        export_visual_urdf(root/"docs/physical_ai",args.visual_urdf)
    elif args.urdf:
        args.urdf.write_text(render_urdf(root/"docs/physical_ai"),encoding="utf-8")
    elif args.step:
        volume = export_shaft_step(root/"docs/physical_ai",args.step)
        print(f"Verified STEP volume {volume:.6f} mm³")
    else:
        output = args.output or root/"docs/physical_ai/transfer-shaft.svg"
        output.write_text(render_shaft(root/"docs/physical_ai"),encoding="utf-8")
