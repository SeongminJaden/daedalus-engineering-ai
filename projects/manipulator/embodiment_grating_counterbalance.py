"""Four stationary shoulder holds with one hypothetical, tension-only extension spring."""
import math
from . import embodiment_grating_drive_requirements as drive

SOURCE = ("embodiment-grating-drive-requirements-v1.json","7df0e847a94f323de7d8805d42fe664f914a690b7d3af63a7e96e05c09ecad7f")
SPRING = dict(lug_radius_m=.025,anchor_xy_m=[0.,.050],free_pin_length_m=.045,
              wire_diameter_m=.0006,mean_coil_diameter_m=.006,active_turns=30,
              shear_modulus_pa=79e9,density_kg_m3=7850.,initial_tension_n=0.)


def properties(s):
    wire,d,n = s["wire_diameter_m"],s["mean_coil_diameter_m"],s["active_turns"]
    k = s["shear_modulus_pa"]*wire**4/(8*d**3*n)
    return dict(rate_n_m=k,outer_diameter_m=d+wire,active_wire_mass_estimate_kg=
                s["density_kg_m3"]*math.pi*wire**2/4*n*math.hypot(math.pi*d,wire),
                active_body_free_length_m=n*wire)


def at_angle(q,s):
    props = properties(s)
    x,y = s["lug_radius_m"]*math.cos(q),s["lug_radius_m"]*math.sin(q)
    ax,ay = s["anchor_xy_m"]
    dx,dy = ax-x,ay-y
    length = math.hypot(dx,dy)
    if length == 0:
        raise ValueError("Coincident pins")
    extension = max(0.,length-s["free_pin_length_m"])
    k = props["rate_n_m"]
    force = k*extension+s["initial_tension_n"] if extension else 0.
    fx,fy = force*dx/length,force*dy/length
    arm = (x*dy-y*dx)/length
    index = s["mean_coil_diameter_m"]/s["wire_diameter_m"]
    wahl = (4*index-1)/(4*index-4)+.615/index
    wire_stress = wahl*8*force*s["mean_coil_diameter_m"]/(math.pi*s["wire_diameter_m"]**3)
    return dict(q_rad=q,lug_xy_m=[x,y],pin_distance_m=length,extension_m=extension,tension_n=force,
                signed_moment_arm_m=arm,force_on_lug_xy_n=[fx,fy],assist_nm=x*fy-y*fx,
                energy_j=.5*k*extension**2+s["initial_tension_n"]*extension,
                estimated_coil_shear_pa=wire_stress)


def audit():
    doc = drive.io.read(drive.io.choice.ROOT,SOURCE)
    props = properties(SPRING)
    ident = doc["candidate"]
    caps = doc["registered_caps"]
    allowance = caps["mass_kg"]-ident["mass_kg"]
    # Worst signed gravity contribution if ALL added mass including fittings lies inside this radius.
    com_radius = .050
    loss = allowance*9.80665*com_radius
    rows = []
    for h in doc["holds"]:
        spring = at_angle(h["q_rad"][1],SPRING)
        residual = h["shoulder_nm"]-spring["assist_nm"]
        peak = max(h["remaining_peak_nm"],abs(residual))
        margin = caps["requested_torque_nm"]-peak
        rows.append(dict(donor=h["donor"],stage=h["stage"],spring=spring,original_shoulder_nm=h["shoulder_nm"],
                         residual_shoulder_nm=residual,peak_actuator_nm=peak,torque_margin_nm=margin,
                         conditional_margin_with_added_mass_nm=caps["requested_torque_nm"]-max(h["remaining_peak_nm"],abs(residual)+loss),
                         donor_forearm_checks_pass=h["structural_and_stock_pass"],hold_torque_pass=margin>=0))
    points=[SPRING["anchor_xy_m"],*(r["spring"]["lug_xy_m"] for r in rows)]
    rad = props["outer_diameter_m"]/2
    box = [[min(v[i] for v in points)-rad,max(v[i] for v in points)+rad] for i in (0,1)]+[[-rad,rad]]
    return dict(schema="daedalus.grating_counterbalance.v1",sources=dict([SOURCE]),candidate=ident,
                formula_inputs=SPRING,properties=props,holds=rows,all_hold_torque_pass=all(r["hold_torque_pass"] for r in rows),
                conditional_added_mass_torque_pass=all(r["conditional_margin_with_added_mass_nm"]>=0 for r in rows),
                total_added_mass_allowance_kg=allowance,allowance_after_active_wire_estimate_kg=allowance-props["active_wire_mass_estimate_kg"],
                assumed_max_added_mass_com_radius_m=com_radius,conditional_added_mass_gravity_bound_nm=loss,
                local_sampled_capsule_box_m=box,installed_mass_kg=None,installed_clearance=None,qualified=None,
                scope="Hypothetical two-pin spring in the plane normal to positive shoulder rotation. At q=0 the lug points "
                      "along local +x; +y is 90 degrees in the direction of increasing q. Zero initial tension and illustrative "
                      "steel properties. Coil-only mass excludes hooks, bosses and fasteners. Local box encloses a straight "
                      "spring tube at the four holds; mount interfaces and interference are unverified. Conditional mass "
                      "bound concerns the shoulder axis alone. Bearing/bracket loads, fatigue, coil allowables, other-axis "
                      "mass effects and moving behavior are unassessed. No new structural or dynamic qualification.")


if __name__=="__main__":
    print(drive.io.choice.encoded(audit()),end="")
