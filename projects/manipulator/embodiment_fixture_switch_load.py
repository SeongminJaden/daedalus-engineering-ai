"""One-sided equivalent-static responses at recorded zero-order-held torque changes."""
import json
import numpy as np

from core.materials import get_material
from physics.dynamics.equations import inverse_dynamics, mass_matrix
from .embodiment_forward import point_terms
from .embodiment_fixture_wrench import DENSITY
from .embodiment_fixture_tracked_load import ROOT, frozen_arms, load_spec, structural
from .embodiment_fixture_tracked_pair import CANDIDATE_SHA, frozen, summarize


def study():
    run = frozen("embodiment-fixture-tracked-load-v1.json", CANDIDATE_SHA)
    summarize(run)
    rows = run["states"]
    choice, arm = next((c,a) for r,c,a in frozen_arms() if r == run["role"])
    if choice["design_sha256"] != run["design_sha256"]:
        raise ValueError("Frozen design mismatch")
    spec = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    mass, com = run["physical_payload_kg"], spec["controller"]["known_payload_center_tool_m"]
    section = arm.link("forearm")
    props = section.genome.section_properties()
    e = get_material(section.genome.material_id).axial_modulus_pa()
    beam = (section.length_m,e*props.i_y_m4,e*props.i_x_m4)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm")
    peaks = {"transfer":{}, "hold":{}}
    counts = {"transfer":0, "hold":0}
    for i in range(2,len(rows),2):
        row = rows[i]
        q, v = (np.array(row[k]) for k in ("q_rad","velocity_rad_s"))
        inertia, gravity, bias = point_terms(arm,q,v,mass,com)
        m = mass_matrix(arm,q,DENSITY)+inertia
        b = inverse_dynamics(arm,q,v,np.zeros(arm.dof),DENSITY)+gravity+bias
        def response(torques):
            tau = np.array(torques)
            a = np.linalg.solve(m,tau-b)
            return dict(applied_nm=torques, acceleration_rad_s2=a.tolist(), **structural(arm,beam,elbow,q,v,a,tau,mass,com))
        left, right = response(rows[i-1]["applied_nm"]), response(row["applied_nm"])
        if any(json.dumps(val) != json.dumps(row[k]) for k,val in right.items()):
            raise ValueError("Recomputed right-hand response differs from archive")
        period = "transfer" if i < 384 else "hold"
        counts[period] += int(left["applied_nm"] != right["applied_nm"])
        measures = dict(max_joint_accel_jump_rad_s2=float(np.max(np.abs(np.subtract(right["acceleration_rad_s2"],left["acceleration_rad_s2"])))),
                        absolute_peak_stress_jump_pa=abs(abs(right["signed_root_normal_pa"])-abs(left["signed_root_normal_pa"])),
                        tool_bend_norm_jump_m=abs(right["tool_bend_m"]-left["tool_bend_m"]),
                        tool_bend_vector_jump_m=float(np.linalg.norm(np.subtract(right["tool_bend_base_m"],left["tool_bend_base_m"]))))
        for k,val in measures.items():
            if k not in peaks[period] or val > peaks[period][k]["value"]:
                peaks[period][k] = dict(value=val,tick=i,time_s=i/192,q_rad=q.tolist(),velocity_rad_s=v.tolist(),left=left,right=right)
    return dict(schema="daedalus.fixture_switch_load.v1", source_sha256=CANDIDATE_SHA, task_id=run["task_id"],
                split=run["split"], design_sha256=run["design_sha256"], changed_torque_sites=counts,
                right_hand_sites_matched=383,peak_absolute_jumps=peaks,
                scope="Switch states at 1/96 through 383/96 s. Both torques are evaluated at identical q and v. "
                      "The switch at 2 s is grouped with hold. Peak stress change compares the absolute most-loaded "
                      "corner on each side. These instantaneous equivalent-static changes omit flexible transients.")


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
