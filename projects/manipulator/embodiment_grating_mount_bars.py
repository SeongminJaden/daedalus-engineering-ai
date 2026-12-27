"""Two minimum-length square cantilevers connecting the selected stand-off pins."""
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_cap_plunger_transfer as cap
from . import embodiment_grating_spring_standoff as prior

io = prior.io
SOURCE = ("embodiment-grating-spring-standoff-v1.json","93280fe7edb9546377e8891cb253f4252d8d42395852a871df80e52d425e5afa")
BAR = dict(side_m=.004,young_pa=69e9,poisson=.33,density_kg_m3=2700.,illustrative_allowable_pa=100e6,
           illustrative_tip_limit_m=.001,gravity_m_s2=9.80665)


def beam(length,force,axis):
    """Ideal fixed root. Local coordinates coincide with the rectangular stock axes."""
    side,e = BAR["side_m"],BAR["young_pa"]
    area,inertia = side**2,side**4/12
    mass = length*area*BAR["density_kg_m3"]
    weight = mass*BAR["gravity_m_s2"]
    axial = float(force[axis])
    transverse = np.delete(np.asarray(force,dtype=float),axis)
    lateral = float(np.linalg.norm(transverse))
    # Bound axial and corner bending stresses separately for an arbitrary gravity direction.
    bending = (sum(abs(transverse))*length+math.sqrt(2)*weight*length/2)*side/(2*inertia)
    normal = (abs(axial)+weight)/area+bending
    shear = 1.5*(lateral+weight)/area
    equivalent = math.hypot(normal,math.sqrt(3)*shear)
    shear_rigidity = (5/6)*area*e/(2*(1+BAR["poisson"]))
    lateral_tip = ((lateral/3+weight/8)*length**3/(e*inertia)+(lateral+weight/2)*length/shear_rigidity)
    axial_tip = (abs(axial)+weight/2)*length/(area*e)
    euler = math.pi**2*e*inertia/(4*length**2)
    return dict(span_m=length,bar_mass_kg=mass,tip_force_local_n=list(map(float,force)),axial_n=axial,transverse_n=lateral,
                root_spring_moment_nm=lateral*length,stress_bound_pa=equivalent,tip_deflection_bound_m=math.hypot(lateral_tip,axial_tip),
                euler_load_n=euler,compressive_load_bound_n=max(0.,-axial)+weight)


def audit():
    layout,ref,rate = map(io.pinned,(SOURCE,prior.mount.choice.MOTION,prior.mount.RATE))
    if layout["sources"].get(prior.mount.choice.MOTION[0])!=prior.mount.choice.MOTION[1] or layout["sources"].get(prior.mount.RATE[0])!=prior.mount.RATE[1]:
        raise ValueError("Changed layout inputs")
    _,_,starts,_,_ = prior.mount.motion.source.prepare()
    rows = []
    for c,tr,start in zip(layout["rows"],ref["cases"],starts,strict=True):
        arm = cap.sim.source.transfer.wall.section_arm(start[0],prior.mount.motion.deep.SECTION_MM)
        if c["donor"]!=tr["donor"] or cap.sim.source.transfer.wall.properties(arm)["design_sha256"]!=layout["design"]["arm_sha256"]:
            raise ValueError("Changed goal or stock")
        samples = []
        for s in c["samples"]:
            pose = forward_kinematics(arm,tr["samples"][s["tick"]]["q_rad"])
            a,b = (np.asarray(s[k]) for k in ("anchor_world_m","lug_world_m"))
            force = (a-b)/np.linalg.norm(a-b)*s["spring_tension_n"]
            bars = {}
            for name,tip_load in (("anchor",-force),("lug",force)):
                h = s["attachment"][name]
                axis = 1 if name=="anchor" else 2
                host = arm.link(h["host"])
                local = np.asarray(h["local_m"])
                face = (host.genome.section.outer_height_m if axis==1 else host.genome.section.outer_width_m)/2
                root = local.copy()
                root[axis] = face
                length = float(local[axis]-face)
                if length<=0 or not math.isclose(length,h["pin_center_to_material_m"],abs_tol=1e-12,rel_tol=0):
                    raise ValueError("Assumed face does not realize measured minimum attachment span")
                load = pose.link_transforms[h["host"]][:3,:3].T@tip_load
                result = beam(length,load,axis)
                result.update(root_local_m=root.tolist(),tip_local_m=local.tolist(),host=h["host"])
                bars[name]=result
            samples.append(dict(tick=s["tick"],bars=bars))
        rows.append(dict(donor=c["donor"],samples=samples))
    bars = [b for c in rows for s in c["samples"] for b in s["bars"].values()]
    masses = {k:max(s["bars"][k]["bar_mass_kg"] for c in rows for s in c["samples"]) for k in ("anchor","lug")}
    remaining = layout["remaining_mass_for_ends_and_mounts_kg"]-sum(masses.values())
    # Parent-mounted anchor contributes no shoulder-axis gravitational torque. Conservatively
    # treat the entire active coil as moving at the larger radial pin distance (50 mm).
    coil = rate["selected"]["properties"]["active_wire_mass_estimate_kg"]
    lug_radius = layout["spring_spec"]["lug_radius_m"]
    radius = max(lug_radius,math.hypot(*layout["spring_spec"]["anchor_xy_m"]))
    moment = coil*radius + masses["lug"]*lug_radius
    max_extra = (layout["max_adverse_added_gravity_first_moment_kg_m"]-moment)/radius
    return dict(schema="daedalus.grating_mount_bars.v1",sources=dict((SOURCE,prior.mount.choice.MOTION,prior.mount.RATE)),
                material_and_geometry=BAR,rows=rows,bar_masses_kg=masses,remaining_mass_for_fittings_kg=remaining,
                added_gravity_first_moment_bound_kg_m=moment,remaining_moving_mass_at_50mm_kg=max_extra,
                ideal_section_checks=dict(mass=remaining>=0,known_gravity_moment=max_extra>=0,
                    stress=all(b["stress_bound_pa"]<=BAR["illustrative_allowable_pa"] for b in bars),
                    tip_deflection=all(b["tip_deflection_bound_m"]<=BAR["illustrative_tip_limit_m"] for b in bars),
                    euler_buckling=all(b["compressive_load_bound_n"]<b["euler_load_n"] for b in bars)),
                installed_qualification=None,scope="Gross bars with ideal clamps and pin loads, hypothetical isotropic material. "
                "Parent root lies on stock end edge. Finite root pads, holes, hooks, welds, local strength and bracket/drive "
                "interference unverified; short lug beam estimates omit local compliance. Gravity bound assumes coil within "
                "50 mm radial distance, included lug at 25 mm and anchor fixed to shoulder parent. Dynamic inertia, fixture "
                "clearance and influence of bracket flexure on torque are unmeasured.")


if __name__=="__main__":
    print(io.io.prior.encoded(audit()),end="")
