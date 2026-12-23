"""Evaluate bending on the saved 800 Hz rigid replay of one frozen arch action.

The reference TCP at each time is FK of the original rigid joint quintic.
At torque updates the two load states share one joint position and velocity;
both are retained. The final task-goal distance is recorded independently.
Equivalent-static bending is applied in postprocessing, without vibration or
elastic feedback. Sample maxima do not bound intermediate motion.
"""
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics, transform_point
from . import embodiment_arch_terminal_bending as terminal

PARENT = "embodiment-arch-terminal-bending-v1.json"
SHA = "51c337c751668408ce8e4a523566bbcb3fb5d9c5f1a233629c22b439fa868405"
walls = terminal.walls
dyn = terminal.dyn


def replay(arm, reference, execution, prior):
    duration = prior["deadline_s"]
    q0,q1 = [np.array(r["retained_q_rad"]) for r in reference["trial"]["rows"]]
    q,v = q0.copy(),np.zeros_like(q0)
    commands = {c["time_s"]:np.array(c["applied_nm"]) for c in execution["commands"]}
    if list(commands) != dyn.base.command_times(duration):
        raise ValueError("Control clock differs")
    clock = sorted({duration, *commands, *(i/800 for i in range(math.ceil(duration*800)))})
    solve = partial(dyn.point.acceleration,delta=0.,payload_kg=terminal.MASS)
    section = dyn.structure.section(arm)
    beam = section["length_m"],section["ei_y_nm2"],section["ei_z_nm2"]
    samples = []
    held = None
    for i,t in enumerate(clock):
        fk = forward_kinematics(arm,q)
        qr,_,_ = dyn.base.retime.policy.segments.quintic(q0,q1,t/duration,duration)
        ref = forward_kinematics(arm,qr).tool_position()
        tcp = fk.tool_position()
        frame = fk.link_transforms["forearm"]
        wrist = transform_point(frame,[beam[0],0,0])
        if not np.allclose(wrist,fk.joint_origins["j4_wrist_roll"],atol=1e-12,rtol=0):
            raise ValueError("Wrist does not coincide with beam end")
        sides = []
        if held is not None and (t in commands or t == duration):
            sides.append(("left",held))
        if t != duration:
            held = commands.get(t,held)
            sides.append(("right" if t in commands else "interior",held))
        for side,tau in sides:
            a = solve(arm,q,v,tau,2700.)
            wrench = dyn.structure.structure.wrench(arm,q,v,a,terminal.MASS,dyn.TCP)
            residual = abs(wrench["projected_elbow_output_nm"]-tau[2])
            if not residual <= 1e-8:
                raise ValueError("Elbow torque projection mismatch")
            dist = terminal.curvature.loads(arm,q,v,a,terminal.MASS,dyn.TCP)
            slope,disp = terminal.curvature.tip_response(*beam,dist)
            ctrl = dyn.structure.structure.beam.response(arm,beam,(q,v,a),terminal.MASS,wrench,"effective")
            if not np.allclose(disp,ctrl["tip_local_m"],atol=1e-16,rtol=0):
                raise ValueError("Beam responses disagree")
            trans,rot = terminal.tcp_terms(frame[:3,:3],tcp-wrist,slope,disp)
            corrected = tcp+trans+rot
            rigid_err, corrected_err = math.dist(tcp,ref),math.dist(corrected,ref)
            samples.append(dict(time_s=t,side=side,q_rad=q.tolist(),v_rad_s=v.tolist(),a_rad_s2=a.tolist(),
                                applied_nm=tau.tolist(),rigid_tcp_m=tcp.tolist(),estimated_tcp_m=corrected.tolist(),
                                reference_tcp_m=ref.tolist(),slope_local_rad=slope.tolist(),tip_local_m=disp.tolist(),
                                translation_world_m=trans.tolist(),rotation_contribution_world_m=rot.tolist(),
                                rigid_path_error_m=rigid_err,estimated_path_error_m=corrected_err,
                                path_error_change_m=corrected_err-rigid_err,elbow_projection_error_nm=float(residual),
                                peak_stress_pa=ctrl["peak_stress_pa"],tip_displacement_m=ctrl["tip_displacement_m"]))
        if t != duration:
            q,v = dyn.point.fb.midpoint_step(arm,q,v,held,clock[i+1]-t,plant_acceleration=solve)
    last = samples[-1]
    if any(last[k] != prior[k] for k in ("q_rad","v_rad_s","a_rad_s2","applied_nm","rigid_tcp_m","estimated_tcp_m")):
        raise ValueError("Endpoint failed exact parity")
    if len(samples) != execution["structural_samples"]:
        raise ValueError("Changed structural sampling clock")
    for key in ("peak_stress_pa","tip_displacement_m"):
        witness = max(samples,key=lambda r:r[key])
        if any(witness[k] != execution["peaks"][key][k] for k in (key,"time_s","side")):
            raise ValueError("Changed parent peak or clock")
    return samples


def study():
    archive = walls.fixed.load(PARENT,SHA)
    source = walls.fixed.load(terminal.coverage.SOURCE, terminal.coverage.SHA)
    route_file = walls.grid.base.stock.SOURCE
    route = walls.fixed.load(*route_file)
    refs = walls.fixed.load(*walls.prior.SOURCE)
    digest = walls.fixed.bc._digest
    cases = []
    for prior in archive["cases"]:
        change = prior["forearm_change_m"]
        arm = walls.model(change,route["extension_local_x_m"],archive["wall_mm"])
        r, = [p for p in refs["pairs"] if p["forearm_change_m"] == change]
        ref, = [r for r in r["rows"] if r["name"] == terminal.NAME]
        design, = [p for p in source["pairs"] if p["forearm_change_m"] == change]
        row, = [r for r in design["rows"] if r["name"] == terminal.NAME]
        e, = [s["execution"] for s in row["walls"]["4"]["scenarios"] if s["payload_kg"] == terminal.MASS]
        if (digest(arm.model_dump(mode="json")) != prior["design_sha256"]
                or digest(ref["trial"]) != prior["trial_sha256"] or digest(e["commands"]) != prior["commands_sha256"]):
            raise ValueError("Changed plant, joint reference or commands")
        samples = replay(arm,ref,e,prior)
        metrics = ("rigid_path_error_m","estimated_path_error_m","path_error_change_m")
        peaks = {k:max(range(len(samples)),key=lambda idx:samples[idx][k]) for k in metrics}
        cases.append(dict(**{k:prior[k] for k in ("forearm_change_m","design_sha256","seed_sha256","trial_sha256",
                          "commands_sha256","target_sha256","response_sha256","rigid_goal_error_m","estimated_goal_error_m")},
                          samples=samples,samples_sha256=digest(samples),peak_indices=peaks,
                          min_change_index=min(range(len(samples)),key=lambda i:samples[i]["path_error_change_m"])))
    return dict(schema="daedalus.arch_path_bending.v1",scope=__doc__, sources={PARENT:SHA,**archive["sources"]},
                **{k:archive[k] for k in ("contract_sha256","checkpoint_file_sha256","protocol","payload_kg","wall_mm","task","target_name")},
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
