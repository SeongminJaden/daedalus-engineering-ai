"""Direct bracket wrench and forearm beam response on the unchanged tracked rigid plant."""
import json
import numpy as np

from core.assembly import forward_kinematics, gravity_vector
from core.materials import get_material
from . import embodiment_riser_bracket_tracking as tracking
from . import embodiment_fixture_section_screen as beam
from .embodiment_fixture_section_ramp_stress import matched_point

PARENT = "embodiment-riser-bracket-tracking-v1.json"
PARENT_SHA = "46d874acb1fed489ad3e501a926b38e6bf26020a5eef3ddc566f16f6fbbd219f"


def tip_wrench(arm, q, v, a, bracket):
    dyn = tracking.adapter.prior
    fk = forward_kinematics(arm,q)
    tool = fk.tool
    center = tool[:3,3] + tool[:3,:3] @ bracket["center_tool_m"]
    names = [j.name for j in arm.actuated_joints()]
    omega = np.zeros(3)
    alpha = np.zeros(3)
    for name, speed, acc in zip(names,v,a,strict=True):
        axis = fk.joint_axes[name]
        alpha += axis*acc + np.cross(omega,axis)*speed
        omega += axis*speed
    acceleration = dyn._payload_point_acceleration(fk,names,center,v,a)
    I = tool[:3,:3] @ bracket["inertia_at_center_tool_axes_kg_m2"] @ tool[:3,:3].T
    force = bracket["mass_kg"] * (gravity_vector()-acceleration)
    spin = -(I @ alpha + np.cross(omega,I @ omega))
    frame = fk.link_transforms["forearm"]
    ax = frame[:3,:3]
    tip = frame[:3,3] + ax[:,0]*arm.link("forearm").length_m
    moment = np.cross(center-tip,force)+spin
    # Shift this equivalent distal wrench back to every joint axis in world coordinates.
    tau = np.array([-fk.joint_axes[n] @ (moment+np.cross(tip-fk.joint_origins[n],force)) for n in names])
    return ax.T@force, ax.T@moment, ax.T@(tool[:3,3]-tip), tau


def evaluate(*, torque_addition=None, early_payload_fit=None, physical_wall_mm=None):
    fb = tracking.adapter.prior.gravity.attachment.sampled.feedback
    fixture = fb.runner.fixture
    src = fixture.load(PARENT,PARENT_SHA)
    ref = fixture.load(fb.PARENT,fb.PARENT_SHA)
    bracket = fixture.load(tracking.adapter.prior.gravity.PARENT,tracking.adapter.prior.gravity.PARENT_SHA)["cases"]["nominal"]
    _, _, base = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    dims = list(ref["section_mm"])
    if physical_wall_mm is not None:
        dims[2] = physical_wall_mm
    arm = beam.section_arm(base,dims)
    mesh = fixture.load("embodiment-fixture-beam-convergence-v1.json",beam.BEAM_SHA)
    link = arm.link("forearm")
    prop = link.genome.section_properties()
    E = get_material(link.genome.material_id).axial_modulus_pa()
    ei = (E*prop.i_y_m4,E*prop.i_x_m4)
    ga = mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]*prop.area_m2
    support = ref["effective_support_nm_rad"]
    cap = src["limits"]["displacement_limit_m"]
    peaks, count, residual, lo, hi, impossible = {}, 0, 0., 1, beam.MAX, 0
    def observe(state, link, moment, static, coef):
        nonlocal count, residual, lo, hi, impossible
        if link.genome.section.wall_thickness_m != dims[2]/1000:
            raise ValueError("Tracked structural geometry differs from bracket response section")
        if state["tick"] != count:
            raise ValueError("Missing structural state")
        count += 1
        q,v,a = (np.array(state[k]) for k in ("q_rad","velocity_rad_s","acceleration_rad_s2"))
        force,tip_m,lever,tau = tip_wrench(arm,q,v,a,bracket)
        expected = tracking.adapter.prior.increment(arm,q,v,a,bracket).sum(axis=0)
        residual = max(residual,float(np.max(abs(tau-expected))))
        row = dict(force_at_root_n_m=[0.]*3, force_gradient_n_m2=[0.]*3, intrinsic_couple_nm_per_m=[0.]*3,
                   distal_force_n=force, distal_tip_moment_nm=tip_m)
        end,root,m = beam.response(link.length_m,*ei,ga,row)
        slope,_ = beam.tip_response(link.length_m,*ei,row)
        d,c,_,_ = beam.propagate(end,root,slope,m,lever)
        result = matched_point(state,link,moment+m,static+d,coef+c,support=support)
        interval = beam.bounds(static+d,coef+c,cap)
        if interval is None:
            impossible += 1
        else:
            lo,hi = max(lo,interval[0]),min(hi,interval[1])
        for name in ("displacement_m","bending_pa"):
            if name not in peaks or abs(result[name])>abs(peaks[name][name]):
                peaks[name] = dict(**result, bracket_tip_force_local_n=force.tolist(),bracket_tip_moment_local_nm=tip_m.tolist(),
                                   legacy_displacement_same_tick_m=float(np.linalg.norm(static+coef/support)),
                                   direct_tool_displacement_local_m=(d+c/support).tolist())
    replay = tracking.study(observe_structure=observe, torque_addition=torque_addition, early_payload_fit=early_payload_fit, physical_wall_mm=physical_wall_mm)
    if (torque_addition is None and replay != src) or count != replay["pose_count"]-1 or not residual < 1e-11:
        raise ValueError("Tracked replay, sample roster or bracket inverse-dynamics projection differs")
    feasible = impossible==0 and lo<=hi
    minimum = beam.value(lo) if feasible else None
    upper = beam.value(hi) if feasible and hi!=beam.MAX else None
    headroom = support-minimum if feasible else None
    passes = feasible and headroom>=src["limits"]["required_margin_nm_rad"] and (upper is None or support<=upper)
    return replay, dict(schema="daedalus.riser_bracket_structure.v1",parent_sha256=PARENT_SHA,
                pose_sha256=replay["pose_sha256"],structural_samples=count, max_joint_wrench_residual_nm=residual,
                support_nm_rad=support, displacement_limit_m=cap, required_stiffness_margin_nm_rad=src["limits"]["required_margin_nm_rad"],
                minimum_support_nm_rad=minimum, maximum_support_nm_rad=upper, support_headroom_nm_rad=headroom,
                no_finite_support_samples=impossible, support_margin_pass=passes, peaks=peaks,
                legacy_peak_m=replay["augmented"]["sampled_legacy_displacement_m"], displacement_pass=peaks["displacement_m"]["displacement_m"]<=cap,
                rigid_failures=replay["rigid_failures"],transfer_rms_m=replay["augmented"]["transfer_rms_m"],
                scope="One-way sampled bending, shear and rotational support response including the direct bracket "
                      "force and moment. No flex feedback, torsional twist, axial strain, mount strength or intersample bound.")


def study():
    return evaluate()[1]


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
