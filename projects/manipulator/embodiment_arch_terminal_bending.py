"""Terminal TCP bending estimate for one archived issued arch action on two arm lengths.

Replay saved torques in the rigid 800 Hz midpoint plant. At the deadline, under
the last held input (left limit), apply the clamped forearm's equivalent-static
transverse displacement and small-angle rotation to its rigid downstream chain.
No flex feedback, vibration, new inference or continuous-time performance claim.
"""
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics, transform_point
from . import embodiment_arch_issued_wall as walls
from . import embodiment_arch_policy_coverage as coverage
from . import embodiment_fixture_curvature as curvature

MASS = .125
NAME = "x+6_z+0"
dyn = walls.prior.dyn


def terminal(arm, q0, duration, execution, goal):
    q = np.asarray(q0, dtype=float)
    v = np.zeros_like(q)
    commands = {c["time_s"]:np.asarray(c["applied_nm"]) for c in execution["commands"]}
    if list(commands) != dyn.base.command_times(duration) or execution["failure"] is not None:
        raise ValueError("Invalid held command schedule")
    clock = sorted({duration, *commands, *(i/800 for i in range(math.ceil(duration*800)))})
    solve = partial(dyn.point.acceleration, delta=0., payload_kg=MASS)
    for start, end in zip(clock, clock[1:]):
        if start in commands:
            applied = commands[start]
        q, v = dyn.point.fb.midpoint_step(arm, q, v, applied, end-start, plant_acceleration=solve)
    fk = forward_kinematics(arm, q)
    tcp = fk.tool_position()
    parity = math.dist(tcp, execution["terminal_tcp_m"])
    error = math.dist(tcp, goal)
    final_site = execution["sites"][-1]
    if (not parity <= 1e-12 or final_site["time_s"] != duration
            or not abs(error-final_site["error_m"]) <= 1e-12):
        raise ValueError("Rigid terminal FK or deadline mismatch")
    a = solve(arm, q, v, applied, 2700.)
    return fk, q, v, a, applied, parity


def tcp_terms(rotation, lever, slope, translation):
    return rotation @ translation, np.cross(rotation @ slope, lever)


def study():
    source = walls.fixed.load(coverage.SOURCE, coverage.SHA)
    route_file = walls.grid.base.stock.SOURCE
    refs = walls.fixed.load(*walls.prior.SOURCE)
    route = walls.fixed.load(*route_file)
    sources = {coverage.SOURCE:coverage.SHA, **dict([route_file, walls.prior.SOURCE])}
    if (source["task"] != refs["task"] or source["contract_sha256"] != refs["contract_sha256"]
            or any(source["sources"][name] != sha for name, sha in (route_file, walls.prior.SOURCE))):
        raise ValueError("Source route or contract mismatch")
    cases = []
    for pair in source["pairs"]:
        ref, = [r for r in refs["pairs"] if r["pair_id"] == pair["pair_id"]]
        cmd, = [r for r in ref["rows"] if r["name"] == NAME]
        row, = [r for r in pair["rows"] if r["name"] == NAME]
        if any(row[k] != cmd[k] for k in ("duration_s","goal_m","response_sha256","target_sha256","trial_sha256")):
            raise ValueError("Command identity mismatch")
        q0 = cmd["trial"]["rows"][0]["retained_q_rad"]
        digest = walls.fixed.bc._digest
        arm = walls.model(pair["forearm_change_m"], route["extension_local_x_m"], 4)
        model = row["walls"]["4"]
        if (digest(arm.model_dump(mode="json")) != model["design_sha256"] or digest(cmd["trial"]) != row["trial_sha256"]
                or digest(q0) != pair["seed_sha256"] or row["gate"] != "evaluated"):
            raise ValueError("Seed, design or issued action mismatch")
        e, = [s["execution"] for s in model["scenarios"] if s["payload_kg"] == MASS]
        goal = row["goal_m"]
        fk,q,v,a,tau,parity = terminal(arm, q0, row["duration_s"], e, goal)
        sec = dyn.structure.section(arm)
        if sec != model["section"]:
            raise ValueError("Section mismatch")
        load = dyn.structure.structure.wrench(arm,q,v,a,MASS,dyn.TCP)
        residual = abs(load["projected_elbow_output_nm"] - tau[2])
        if not residual <= 1e-8:
            raise ValueError("Elbow torque projection mismatch")
        beam = (sec["length_m"], sec["ei_y_nm2"], sec["ei_z_nm2"])
        dist = curvature.loads(arm,q,v,a,MASS,dyn.TCP)
        slope, translation = curvature.tip_response(*beam,dist)
        ctrl = dyn.structure.structure.beam.response(arm,beam,(q,v,a),MASS,load,"effective")
        alt_slope, _ = curvature.tip_response(*beam,dist,quadrature=True)
        if not (np.allclose(translation,ctrl["tip_local_m"],atol=1e-16,rtol=0)
                and np.allclose(slope,alt_slope,atol=1e-15,rtol=0)):
            raise ValueError("Beam integration mismatch")
        frame = fk.link_transforms["forearm"]
        tip = transform_point(frame,[sec["length_m"],0,0])
        if not np.allclose(tip,fk.joint_origins["j4_wrist_roll"],atol=1e-12,rtol=0):
            raise ValueError("Beam end differs from wrist joint")
        tcp = fk.tool_position()
        lever = tcp-tip
        trans, rot = tcp_terms(frame[:3,:3],lever,slope,translation)
        estimated = tcp+trans+rot
        rigid_error = math.dist(tcp,goal)
        estimated_error = math.dist(estimated,goal)
        cases.append(dict(forearm_change_m=pair["forearm_change_m"],design_sha256=model["design_sha256"],
                          seed_sha256=pair["seed_sha256"],target_sha256=row["target_sha256"],goal_m=goal,
                          response_sha256=row["response_sha256"],trial_sha256=row["trial_sha256"],
                          commands_sha256=digest(e["commands"]), deadline_s=row["duration_s"], side="left",
                          held_command_start_s=e["commands"][-1]["time_s"], q_rad=q.tolist(),v_rad_s=v.tolist(),
                          a_rad_s2=a.tolist(),applied_nm=tau.tolist(),elbow_projection_error_nm=float(residual),
                          rigid_parity_error_m=parity,rigid_tcp_m=tcp.tolist(),estimated_tcp_m=estimated.tolist(),
                          beam_end_world_m=tip.tolist(),tcp_lever_world_m=lever.tolist(),slope_local_rad=slope.tolist(),
                          translation_local_m=translation.tolist(),translation_world_m=trans.tolist(),
                          rotation_contribution_world_m=rot.tolist(),rigid_goal_error_m=rigid_error,
                          estimated_goal_error_m=estimated_error,error_change_m=estimated_error-rigid_error,
                          estimated_goal_pass=estimated_error<=source["protocol"]["goal_tolerance_m"]))
    return dict(schema="daedalus.arch_terminal_bending.v1", scope=__doc__, sources=sources, task=source["task"],
                checkpoint_file_sha256=source["checkpoint_file_sha256"],contract_sha256=source["contract_sha256"],
                protocol=source["protocol"],target_name=NAME,wall_mm=4,payload_kg=MASS,cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
