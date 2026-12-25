"""Model-based computed-torque compensation on the reused AK80 lateral development target."""
import json
import math

import numpy as np

from core.assembly import forward_kinematics
from . import embodiment_lateral_rotor_replay as prior

SOURCE = "embodiment-lateral-rotor-replay-v1.json"
SHA = "7379321f83f0cb3714e79d6c8f2627d9c27e94b7ab29cf44cfefd0421b4cd0f5"
PART = "cubemars_ak80_64_kv80"
loaded = prior.loaded


def compensate(unmodified, acceleration, shoulder, inertia):
    if not math.isfinite(inertia) or inertia < 0:
        raise ValueError("Invalid controller rotor inertia")
    request = np.array(unmodified, copy=True)
    request[shoulder] += inertia * acceleration[shoulder]
    return request


def audit():
    source = prior.source
    parent = source.radial.previous.pinned(source.ARCHIVE.with_name(SOURCE), SHA)
    control = parent["runs"][PART]
    base = parent["runs"]["zero"]
    script = control["trace"]
    refs = [dict(time_s=t["time_s"], reference_q_rad=t["reference_q_rad"]) for t in script]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    inertia = prior.sizing.references()[PART]["ideal_output_rotor_inertia_kg_m2"]
    if (source.digest(refs) != parent["references_sha256"] or source.digest(script) != control["trace_sha256"]
            or source.digest(base["trace"]) != base["trace_sha256"] or base["trace"][0] != script[0]
            or control["inertia_kg_m2"] != inertia or len(script) != 17
            or source.transfer.wall.properties(arm)["design_sha256"] != parent["design_sha256"]):
        raise ValueError("Unmatched control evidence")
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = prior.plant(shoulder, inertia)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    stock = prior.sizing.physics.schedule.stock_evaluator(arm)
    q, v = map(np.array, (script[0]["q_rad"],script[0]["qd_rad_s"]))
    knots = [refs[0]["reference_q_rad"],refs[-1]["reference_q_rad"]]
    limits = parent["limits"]
    previous = stop = None
    rows, samples, stocks = [], [], []
    for tick, expected in enumerate(refs):
        ref, speed, acc = loaded.reference(knots,[16],tick)
        if ref.tolist() != expected["reference_q_rad"] or expected["time_s"] != tick/32:
            raise ValueError("Changed reference")
        error = math.dist(forward_kinematics(arm,q).tool_position(),parent["goal_m"])
        row = dict(tick=tick, time_s=tick/32, q_rad=q.tolist(), qd_rad_s=v.tolist(), reference_q_rad=ref.tolist(),
                   error_m=error, command=None)
        rows.append(row)
        stocks.append(stock(row))
        applied = None
        if tick < 16:
            acceleration = acc + 36*(ref-q) + 12*(speed-v)
            rigid = loaded.payload.torque(arm,q,v,acceleration,loaded.MASS)
            request = compensate(rigid,acceleration,shoulder,inertia)
            cap = limits["torque_cap_nm"]
            applied = np.clip(request,-cap,cap)
            row["command"] = dict(requested_nm=request.tolist(), applied_nm=applied.tolist(),
                                  rotor_term_nm=float(inertia*acceleration[shoulder]),
                                  clipped_joints=np.flatnonzero(applied != request).tolist())
        for side, tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                result = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),loaded.MASS,tau,elbow)
                samples.append(dict(tick=tick,side=side,stress_pa=result["peak_stress_pa"],
                                    displacement_m=result["tip_displacement_m"],projection_error_nm=result["elbow_projection_error_nm"]))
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
    peaks = {k:max(s[k] for s in samples) for k in ("stress_pa","displacement_m")}
    checks = dict(completed=stop is None and rows[-1]["tick"] == 16,
                  tracking=error <= limits["goal_limit_m"] if stop is None else None, unclipped=clips == 0,
                  stress_pa=peaks["stress_pa"] <= limits["stress_limit_pa"],
                  displacement_m=peaks["displacement_m"] <= limits["displacement_limit_m"],
                  stock=all(len(s["pairs"]) == 10 and all(p["status"] == "positive_gap" for p in s["pairs"]) for s in stocks))
    result = dict(checks=checks,passed=all(x is True for x in checks.values()),stop=stop,**peaks,
                  terminal_error_m=error if stop is None else None,clipped_commands=clips,
                  peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                  min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),
                  trace=rows,trace_sha256=source.digest(rows),beam=samples,stock_sha256=source.digest(stocks))
    fields = ("checks","passed","stop","terminal_error_m","clipped_commands","peak_requested_nm","stress_pa","displacement_m","min_gap_mm","trace_sha256")
    return dict(schema="daedalus.lateral_rotor_compensation.v1", parent_sha256=SHA,part=PART,inertia_kg_m2=inertia,
                **{k:parent[k] for k in ("design_sha256","start_sha256","references_sha256","policy_sha256","goal_m","task","limits","command")},
                evaluation_use="reused_development",independent_evaluation=None,
                controls={k:{f:r[f] for f in fields} for k,r in (("zero",base),("uncompensated",control))},
                compensated=result)


if __name__ == "__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
