"""One analytically sized anchor height with fixed width and unchanged rotating lug."""
import math
from . import embodiment_two_datum_design_search as prior

io = prior.io
SOURCE = ("embodiment-grating-mount-bars-v1.json","30e1d6cb0b796a80b57c857a50ee3d7ea85dd62ddef99949281f34e6de6a51d8")
INCREMENT_M = .0005


def rectangular(length,force,width,height,material):
    e,g = material["young_pa"],material["gravity_m_s2"]
    area = width*height
    ix,iz = height*width**3/12,width*height**3/12
    mass = area*length*material["density_kg_m3"]
    weight = mass*g
    fx,fy,fz = force
    lateral = math.hypot(fx,fz)
    axial = abs(fy)
    transverse_rigidity = 5/6*area*e/(2*(1+material["poisson"]))
    # Separate the dominant local-x tip bending, which scales exactly as height^-3.
    dominant = abs(fx)*length**3/(3*e*iz)
    remainder = (abs(fz)*length**3/(3*e*ix)+weight*length**3/(8*e*min(ix,iz))
                 +(lateral+weight/2)*length/transverse_rigidity+(axial+weight/2)*length/(area*e))
    sx,sz = height/(2*iz),width/(2*ix)
    bend = length*(abs(fx)*sx+abs(fz)*sz+weight/2*math.hypot(sx,sz))
    stress = math.hypot((axial+weight)/area+bend,math.sqrt(3)*1.5*(lateral+weight)/area)
    buckling = math.pi**2*e*min(ix,iz)/(4*length**2)
    return dict(mass_kg=mass,dominant_bending_m=dominant,remainder_bound_m=remainder,
                deflection_bound_m=dominant+remainder,stress_bound_pa=stress,euler_load_n=buckling,
                compression_bound_n=max(0.,-fy)+weight)


def size(rows,m):
    width = m["side_m"]
    controls = [rectangular(r["span_m"],r["tip_force_local_n"],width,width,m) for r in rows]
    # With h >= w every remainder term is nonincreasing, including distributed self-weight.
    remainder = max(c["remainder_bound_m"] for c in controls)
    available = m["illustrative_tip_limit_m"]-remainder
    if available<=0:
        raise ValueError("No certified height from this analytical bound")
    required = max(width,width*(max(c["dominant_bending_m"] for c in controls)/available)**(1/3))
    return dict(continuous_height_bound_m=required,height_m=math.ceil(required/INCREMENT_M)*INCREMENT_M,
                fixed_remainder_bound_m=remainder,increment_m=INCREMENT_M)


def audit():
    src = io.read(io.choice.ROOT,SOURCE)
    m = src["material_and_geometry"]
    rows = [s["bars"]["anchor"] for r in src["rows"] for s in r["samples"]]
    design = size(rows,m)
    cases = []
    for r in src["rows"]:
        samples = []
        for s in r["samples"]:
            a = s["bars"]["anchor"]
            result = rectangular(a["span_m"],a["tip_force_local_n"],m["side_m"],design["height_m"],m)
            samples.append(dict(tick=s["tick"],anchor=result,lug=s["bars"]["lug"]))
        cases.append(dict(donor=r["donor"],samples=samples))
    anchors = [s["anchor"] for c in cases for s in c["samples"]]
    lugs = [s["lug"] for c in cases for s in c["samples"]]
    new_mass = max(a["mass_kg"] for a in anchors)
    remaining = src["remaining_mass_for_fittings_kg"]-(new_mass-src["bar_masses_kg"]["anchor"])
    checks = dict(deflection=all(a["deflection_bound_m"]<=m["illustrative_tip_limit_m"] for a in anchors)
                  and all(l["tip_deflection_bound_m"]<=m["illustrative_tip_limit_m"] for l in lugs),
                  stress=all(a["stress_bound_pa"]<=m["illustrative_allowable_pa"] for a in [*anchors,*lugs]),
                  buckling=all(a["compression_bound_n"]<a["euler_load_n"] for a in anchors) and
                  all(l["compressive_load_bound_n"]<l["euler_load_n"] for l in lugs),
                  bar_mass=remaining>=0,moving_first_moment=src["remaining_moving_mass_at_50mm_kg"]>=0)
    return dict(schema="daedalus.grating_rectangular_anchor.v1",source=dict([SOURCE]),material=m,design=design,
                fixed_local_z_width_m=m["side_m"],sized_height_axis="base-column local x",span_axis="base-column local y",
                cases=cases,checks=checks,anchor_mass_kg=new_mass,lug_mass_kg=src["bar_masses_kg"]["lug"],
                remaining_mass_for_fittings_kg=remaining,remaining_moving_mass_at_50mm_kg=src["remaining_moving_mass_at_50mm_kg"],
                combined_fitting_mass_at_50mm_kg=min(remaining,src["remaining_moving_mass_at_50mm_kg"]),
                scope="Ideal fixed-end gross section under archived force vectors and conservative self-weight. "
                      "Nearest-face root remains at stock end edge. Revised footprint, root and pin hardware, available stock, "
                      "installed clearance, fatigue, dynamic response and allowance for manufacturing error are unverified.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
