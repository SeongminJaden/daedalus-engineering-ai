"""Matched 0/250 g sensitivity of equivalent-static TCP bending along one rigid replay.

Each mass uses its own archived applied torques. Wall, goal, within-arm reference,
timing and gains remain fixed. Errors against joint-reference FK and final goal
are separate. Bending has no feedback into the rigid simulation. Results describe
sampled states, including both sides of the torque switch, without hardware claims.
"""
from functools import partial
import json
import math

import numpy as np
from core.assembly import forward_kinematics, transform_point
from . import embodiment_arch_path_bending as baseline

PARENT = "embodiment-arch-path-bending-v1.json"
SHA = "6f4260fdd7b1e75f7f204196f0e4b26b0a8edee8c78635b8014422438cdc9971"
terminal = baseline.terminal
walls = terminal.walls
dyn = terminal.dyn


def replay(arm, execution, mass, ref_case, goal):
    """Use the verified 125 g clock and geometric reference, never its plant state."""
    ref = ref_case["samples"]
    if execution["failure"] or len(ref) != execution["structural_samples"]:
        raise ValueError("Incomplete payload execution")
    log = execution["commands"]
    if [c["time_s"] for c in log] != [r["time_s"] for r in ref if r["side"] == "right"]:
        raise ValueError("Payload control clock mismatch")
    commands = {c["time_s"]:np.array(c["applied_nm"]) for c in log}
    q = np.array(ref[0]["q_rad"])
    if walls.fixed.bc._digest(q.tolist()) != ref_case["seed_sha256"]:
        raise ValueError("Seed differs")
    v = np.zeros_like(q)
    solve = partial(dyn.point.acceleration,delta=0.,payload_kg=mass)
    sec = dyn.structure.section(arm)
    beam = sec["length_m"],sec["ei_y_nm2"],sec["ei_z_nm2"]
    rows = []
    for i,r in enumerate(ref):
        t,side = r["time_s"],r["side"]
        if side == "right":
            tau = commands[t]
        a = solve(arm,q,v,tau,2700.)
        load = dyn.structure.structure.wrench(arm,q,v,a,mass,dyn.TCP)
        residual = abs(load["projected_elbow_output_nm"]-tau[2])
        if not residual <= 1e-8:
            raise ValueError("Elbow torque projection mismatch")
        dist = terminal.curvature.loads(arm,q,v,a,mass,dyn.TCP)
        slope,disp = terminal.curvature.tip_response(*beam,dist)
        stress = dyn.structure.structure.beam.corners(arm.link("forearm"),dist["total_root_force_n"],dist["total_root_moment_nm"])
        fk = forward_kinematics(arm,q)
        frame = fk.link_transforms["forearm"]
        tip = transform_point(frame,[beam[0],0,0])
        if not np.allclose(tip,fk.joint_origins["j4_wrist_roll"],atol=1e-12,rtol=0):
            raise ValueError("Wrist/beam end mismatch")
        tcp = fk.tool_position()
        tr,rot = terminal.tcp_terms(frame[:3,:3],tcp-tip,slope,disp)
        bent = tcp+tr+rot
        rigid_error, bent_error = (math.dist(p,r["reference_tcp_m"]) for p in (tcp,bent))
        rows.append(dict(time_s=t,side=side,reference_tcp_m=r["reference_tcp_m"],q_rad=q.tolist(),v_rad_s=v.tolist(),
                         applied_nm=tau.tolist(),rigid_tcp_m=tcp.tolist(),estimated_tcp_m=bent.tolist(),
                         elbow_projection_error_nm=float(residual),translation_world_m=tr.tolist(),
                         rotation_contribution_world_m=rot.tolist(),rigid_path_error_m=rigid_error,
                         estimated_path_error_m=bent_error,bending_change_m=bent_error-rigid_error,
                         peak_stress_pa=max(map(abs,stress.values())),tip_displacement_m=float(np.linalg.norm(disp))))
        if i+1 < len(ref):
            dt = ref[i+1]["time_s"]-t
            if dt > 0:
                q,v = dyn.point.fb.midpoint_step(arm,q,v,tau,dt,plant_acceleration=solve)
    for k in ("peak_stress_pa","tip_displacement_m"):
        p = max(rows,key=lambda x:x[k])
        if any(p[f] != execution["peaks"][k][f] for f in (k,"time_s","side")):
            raise ValueError("Parent structural peak mismatch")
    last = rows[-1]
    err = math.dist(last["rigid_tcp_m"],goal)
    if (math.dist(last["rigid_tcp_m"],execution["terminal_tcp_m"]) > 1e-12
            or abs(err-execution["sites"][-1]["error_m"]) > 1e-12):
        raise ValueError("Endpoint FK mismatch")
    return dict(payload_kg=mass,commands_sha256=walls.fixed.bc._digest(log),samples=rows,
                samples_sha256=walls.fixed.bc._digest(rows),rigid_goal_error_m=err,
                estimated_goal_error_m=math.dist(last["estimated_tcp_m"],goal),
                rigid_fk_parity_m=math.dist(last["rigid_tcp_m"],execution["terminal_tcp_m"]))


def study():
    base = walls.fixed.load(PARENT,SHA)
    controls = walls.fixed.load(terminal.coverage.SOURCE,terminal.coverage.SHA)
    route_file = walls.grid.base.stock.SOURCE
    route = walls.fixed.load(*route_file)
    if any(base[k] != controls[k] for k in ("task","contract_sha256","checkpoint_file_sha256","protocol")):
        raise ValueError("Task or controller differs")
    cases = []
    for c in base["cases"]:
        pair, = [p for p in controls["pairs"] if p["forearm_change_m"] == c["forearm_change_m"]]
        row, = [r for r in pair["rows"] if r["name"] == base["target_name"]]
        model = row["walls"]["4"]
        arm = walls.model(c["forearm_change_m"],route["extension_local_x_m"],4)
        if (walls.fixed.bc._digest(arm.model_dump(mode="json")) != c["design_sha256"] or model["design_sha256"] != c["design_sha256"]
                or any(row[k] != c[k] for k in ("response_sha256","trial_sha256","target_sha256"))
                or row["duration_s"] != c["samples"][-1]["time_s"] or walls.fixed.bc._digest(c["samples"]) != c["samples_sha256"]):
            raise ValueError("Unmatched arm, command, goal or schedule")
        runs = [replay(arm,s["execution"],s["payload_kg"],c,row["goal_m"]) for s in model["scenarios"] if s["payload_kg"] in (0,.25)]
        if [r["payload_kg"] for r in runs] != [0,.25]:
            raise ValueError("Missing payload pair")
        diffs = []
        for lo,hi in zip(runs[0]["samples"],runs[1]["samples"],strict=True):
            if any(lo[k] != hi[k] for k in ("time_s","side","reference_tcp_m")):
                raise ValueError("Misaligned samples")
            diffs.append(dict(time_s=lo["time_s"],side=lo["side"],
                              **{k:hi[k]-lo[k] for k in ("estimated_path_error_m","rigid_path_error_m","bending_change_m")}))
        cases.append(dict(**{k:c[k] for k in ("forearm_change_m","design_sha256","seed_sha256","target_sha256",
                          "trial_sha256","response_sha256")},reference_125g_samples_sha256=c["samples_sha256"],
                          goal_m=row["goal_m"],runs=runs,delta_250g_minus_0g=diffs))
    return dict(schema="daedalus.arch_path_bending_payload.v1",scope=__doc__,sources={PARENT:SHA,**base["sources"]},
                **{k:base[k] for k in ("task","target_name","wall_mm","protocol","checkpoint_file_sha256","contract_sha256")},
                payloads_kg=[0,.25],cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
