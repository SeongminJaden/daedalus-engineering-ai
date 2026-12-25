"""Conditional matched-start contact replay and design comparison for two registered walls."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.assembly.kinematics import position_jacobian
from . import embodiment_lateral_rotor_replay as rotor
from . import embodiment_bayonet_wall_demand as demand

beam = demand.parent
timegrid = beam.timestep
SHA = "a1d535b3f3c3a580da71fa0dc4a136fd4806ae9c0829ff901a4f2c6e8610d848"
ARCHIVE = demand.ARCHIVE.with_name("embodiment-bayonet-wall-contact-v1.json")
source = demand.source


def decision(run, peak_stress, peak_displacement, cad, limits):
    physical = dict(completed=run["status"]=="completed", torque=run["requested_peak_nm"] is not None
                    and run["requested_peak_nm"]<=limits["torque_cap_nm"],stress=peak_stress is not None and peak_stress<=limits["stress_limit_pa"],
                    displacement=peak_displacement is not None and peak_displacement<=limits["displacement_limit_m"],
                    sampled_stock=len(cad)==5 and all(len(c["pairs"])==10 and all(p["status"]=="positive_gap" for p in c["pairs"]) for c in cad))
    return dict(physical=physical,raw_eligible=all(physical.values()) and run["raw_pass"],
                adaptive_eligible=all(physical.values()) and run["adaptive_target_pass"])


def assess_structure(arm, identity, run, normal, props):
    trace = run["trace"]
    names = [j.name for j in arm.actuated_joints()]
    elbow = names.index("j3_elbow")
    solve = rotor.plant(names.index("j2_shoulder"),identity["inertia_kg_m2"])
    rigidity = tuple(props["beam"][k] for k in ("length_m","ei_y_nm2","ei_z_nm2"))
    rows = []
    for t,s in enumerate(trace):
        q,v = map(np.asarray,(s["q_rad"],s["qd_rad_s"]))
        reaction = -normal*s["force_n"]
        external = position_jacobian(arm,q).T@reaction
        for side,k in (("incoming",t-1),("outgoing",t)):
            if k<0 or trace[k]["command"] is None:
                continue
            motor = np.asarray(trace[k]["command"]["applied_nm"])
            a = solve(arm,q,v,motor+external,2700.)
            load, projected = beam.contact_load(arm,q,v,a,rotor.loaded.MASS,reaction)
            if abs(projected-motor[elbow])>1e-8:
                raise ValueError("Revised arm elbow moment mismatch")
            _,disp = beam.tip_response(*rigidity,load)
            stress = max(map(abs,beam.corners(arm.link("forearm"),load["total_root_force_n"],load["total_root_moment_nm"]).values()))
            rows.append(dict(tick=t,side=side,stress_pa=stress,tip_displacement_m=float(np.linalg.norm(disp))))
    return rows


def audit():
    pin = source.radial.previous.pinned
    fixed = pin(demand.ARCHIVE,SHA)
    old_structure = pin(beam.ARCHIVE,demand.SHA)
    history = pin(timegrid.ARCHIVE,beam.SHA)
    release_module = timegrid.parent.touch
    release = pin(release_module.ARCHIVE,timegrid.parent.drift.SHA)
    protocol = pin(release_module.parent.control.ARCHIVE,release_module.parent.CONTROL_SHA)
    registry = pin(demand.registry.ARCHIVE,demand.REGISTRY_SHA)
    identity = history["identity"]
    case = release["case"]
    old_run = history["refined"]
    if (fixed["trace_sha256"]!=source.digest(old_run["trace"]) or fixed["baseline_identity"]!=identity
            or release["identity"]!=identity or history["state_sha256"]!=source.digest(case["state"])
            or fixed["task_sha256"]!=history["task_sha256"] or history["task_sha256"]!=release["task_sha256"]):
        raise ValueError("Different contact task, trace, model or state")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,4.))
    thin = source.transfer.wall.section_arm(donor,(40,80,3.5))
    props = source.transfer.wall.properties(arm)
    if (props!=registry["properties"]["4.0"] or fixed["cases"]["4.0"]["design_sha256"]!=props["design_sha256"]
            or identity["arm_sha256"]!=source.transfer.wall.properties(thin)["design_sha256"]
            or registry["part"]!=identity["drive"] or registry["rotor_inertia_kg_m2"]!=identity["inertia_kg_m2"]):
        raise ValueError("Different wall or drive")
    state=case["state"]; q=state["q_rad"]
    if (not np.array_equal(forward_kinematics(arm,q).tool,forward_kinematics(thin,q).tool)
            or not np.array_equal(position_jacobian(arm,q),position_jacobian(thin,q))):
        raise ValueError("Different starting contact geometry")
    model=dict(arm_sha256=props["design_sha256"],drive=identity["drive"],inertia_kg_m2=identity["inertia_kg_m2"])
    ceiling = case["conditions"]["overload"]["run"]["original_guarded_target_n"]
    run = timegrid.replay(arm,case,model,protocol,ceiling,2)
    if run["trace"][0]!=old_run["trace"][0] and any(run["trace"][0][k]!=old_run["trace"][0][k] for k in ("q_rad","qd_rad_s","depth_m","normal_speed_m_s")):
        raise ValueError("Different prescribed start")
    rows = assess_structure(arm,model,run,np.asarray(case["normal_world"]),props)
    measure = release_module.transition.commission.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    cad = [measure(run["trace"][t]) for t in (0,75,150,225,300) if t<len(run["trace"])]
    old = decision(old_run,old_structure["stress_witness"]["stress_pa"],old_structure["deflection_witness"]["tip_displacement_m"],
                   old_structure["cad"],fixed["limits"])
    peak_stress=max((r["stress_pa"] for r in rows),default=None)
    peak_displacement=max((r["tip_displacement_m"] for r in rows),default=None)
    new=decision(run,peak_stress,peak_displacement,cad,fixed["limits"])
    return dict(schema="daedalus.bayonet_wall_contact.v1",sources=[SHA,demand.SHA,beam.SHA,timegrid.parent.drift.SHA,
                release_module.parent.CONTROL_SHA,demand.REGISTRY_SHA],task_sha256=fixed["task_sha256"],matched_state_sha256=source.digest(state),
                baseline_trace_sha256=old_run["trace_sha256"],limits=fixed["limits"],candidate_model=model,
                candidate_run=run,candidate_structural_samples=rows,candidate_cad=cad,candidate_peak_stress_pa=peak_stress,
                candidate_peak_displacement_m=peak_displacement,decisions={"3.5":old,"4.0":new},
                blocked_drives=fixed["blocked_drives"],revised_full_prefix=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
