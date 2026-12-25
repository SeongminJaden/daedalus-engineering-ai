"""Known 150 g TCP mass on the frozen connector task, conditional on 125 g release states."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_supervisor as parent

edge = parent.edge
source = parent.source
loaded = edge.prior.transfer.loaded
point = loaded.payload.point
controller = edge.prior.transfer.controller
SHA = "d53cfcd7cac345e04e8f6bfa004ed2e5952d475693d1fbe9174a851f877d708f"
MASS = .150
ARCHIVE = source.ARCHIVE.with_name("embodiment-connector-payload-v1.json")


def plant(joint, inertia, payload_kg):
    if not math.isfinite(inertia) or inertia < 0:
        raise ValueError("Invalid reflected inertia")

    def solve(arm, q, v, torque, density):
        payload_matrix, gravity, velocity = point.terms(arm, q, v, payload_kg)
        matrix = point.mass_matrix(arm, q, density) + payload_matrix
        matrix[joint, joint] += inertia
        bias = point.coriolis_matrix(arm, q, v, density) @ v + point.gravity_torques(arm, q, density) + gravity + velocity
        return np.linalg.solve(matrix, torque - bias)

    return solve


def replay(arm, measure, state, end, goal, limits, plant_inertia, controller_inertia, payload_kg):
    knots = [state["reference_q_rad"], end]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = plant(shoulder,plant_inertia,payload_kg)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    previous = stop = None
    rows, demands, stocks = [], [], []
    for tick in range(17):
        ref,speed,acc = loaded.reference(knots,[16],tick)
        error = math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row = dict(tick=tick,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),error_m=error,command=None)
        rows.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < 16:
            acceleration = acc + 36*(ref-q) + 12*(speed-v)
            request = controller.compensate(loaded.payload.torque(arm,q,v,acceleration,payload_kg),
                                            acceleration,shoulder,controller_inertia)
            applied = np.clip(request,-limits["torque_cap_nm"],limits["torque_cap_nm"])
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),payload_kg,tau,elbow)
                demands.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=sub+1,reason="nonfinite_or_travel")
                break
        if stop:
            break
        previous = applied
    commands = [r["command"] for r in rows if r["command"]]
    clips = sum(bool(c["clipped_joints"]) for c in commands)
    peaks = {k:max(s[k] for s in demands) for k in ("stress_pa","displacement_m")}
    checks = dict(completed=stop is None and rows[-1]["tick"]==16,unclipped=clips==0,
                  stock=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stocks),
                  tracking=error<=limits["goal_limit_m"] if not stop else None,
                  stress_pa=peaks["stress_pa"]<=limits["stress_limit_pa"], displacement_m=peaks["displacement_m"]<=limits["displacement_limit_m"])
    return dict(plant_inertia_kg_m2=plant_inertia,controller_inertia_kg_m2=controller_inertia,
                checks=checks,passed=all(v is True for v in checks.values()),stop=stop,terminal_error_m=error if not stop else None,
                clipped_commands=clips,peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),**peaks,beam=demands,
                stock_sha256=source.digest(stocks),trace_sha256=source.digest(rows),trace=rows)


def summarize(run,limits):
    return dict(checks=run["checks"],passed=run["passed"],stop=run["stop"],clipped_commands=run["clipped_commands"],
                peak_requested_nm=run["peak_requested_nm"],terminal_error_m=run["terminal_error_m"],
                stress_pa=run["stress_pa"],displacement_m=run["displacement_m"],min_gap_mm=run["min_gap_mm"],
                torque_margin_nm=limits["torque_cap_nm"]-run["peak_requested_nm"],
                tracking_margin_m=limits["goal_limit_m"]-run["terminal_error_m"] if run["terminal_error_m"] is not None else None,
                stress_margin_pa=limits["stress_limit_pa"]-run["stress_pa"],
                displacement_margin_m=limits["displacement_limit_m"]-run["displacement_m"])


def audit():
    fixture = source.radial.previous.pinned(parent.ARCHIVE,SHA)
    if (fixture["payload_kg"]!=.125 or fixture["goals_m"]!=parent.GOALS
            or (fixture["control_hz"],fixture["plant_hz"],fixture["deadline_from_release_s"])!=(32,256,.5)):
        raise ValueError("Unexpected parent clock, payload or goals")
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    if source.transfer.wall.properties(arm)["design_sha256"]!=fixture["design_sha256"]:
        raise ValueError("Different arm")
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    parts = edge.prior.transfer.prior.sizing.references()
    limits = fixture["limits"]
    cases = {}
    for part,c in fixture["cases"].items():
        state = c["start"]
        if source.digest(state)!=c["start_sha256"]:
            raise ValueError("Different release")
        inertia = parts[part]["ideal_output_rotor_inertia_kg_m2"]
        rows = {}
        for name,goal in parent.GOALS.items():
            site = c["sites"][name]
            command = site["modes"]["supervisor"]
            key = command["execution_sha256"]
            row = dict(command=command["decision"],parent_status=command["status"],parent_execution_sha256=key,
                       reference_sha256=None,original=None,loaded=None,run=None)
            rows[name] = row
            if key is None:
                continue
            original = c["executions"][key]
            if (source.digest(original)!=key or site["request"]["goal_xyz"]!=goal
                    or site["request"]["tool_xyz"]!=forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
                    or any(state[k]!=original["trace"][0][k] for k in edge.prior.commission.STATE)):
                raise ValueError("Changed command execution, goal or initial state")
            end = command["ik"]["retarget_q_rad"]
            run = replay(arm,measure,state,end,goal,limits,inertia,inertia,MASS)
            refs = [r["reference_q_rad"] for r in original["trace"]]
            if [r["reference_q_rad"] for r in run["trace"]]!=refs[:len(run["trace"])]:
                raise ValueError("Different reference trajectory")
            row.update(reference_sha256=source.digest(refs),original=summarize(original,limits),loaded=summarize(run,limits),run=run)
        cases[part] = dict(start_sha256=c["start_sha256"],sites=rows,
                           passed=sum(r["loaded"] is not None and r["loaded"]["passed"] for r in rows.values()),
                           required=len(parent.GOALS),commissioning_with_150g=None)
    return dict(schema="daedalus.connector_payload.v1",source_sha256=SHA,goals_m=parent.GOALS,task_sha256=fixture["task_sha256"],
                policy_sha256=fixture["policy_sha256"],teacher_sha256=fixture["teacher_sha256"],design_sha256=fixture["design_sha256"],
                original_payload_kg=.125,perturbed_payload_kg=MASS,tcp_local_offset_m=[0.,0.,0.],control_hz=32,plant_hz=256,
                evaluation_use="reused_development",limits=limits,deadline_s=.5,cases=cases,
                scope="Conditional equal-state comparison; changed-load commissioning and attachment transient unassessed")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
