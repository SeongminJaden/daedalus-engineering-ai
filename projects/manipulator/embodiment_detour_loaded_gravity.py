"""Stationary counterfactuals at the achieved states of one 125 g detour replay."""
import json

import numpy as np
from . import embodiment_detour_loaded_retime as source

loaded = source.loaded
SOURCE = source.SOURCE.with_name("embodiment-detour-loaded-retime-v1.json")
SHA = "adb4a8514b346acfc9f43bba92cb6fb94f108ba3d17401bbe84992eb99bb6ebf"
KEYS = ("torque_nm", "stress_pa", "displacement_m")


def static_at(arm, props, elbow, q, mass):
    zero = np.zeros_like(q)
    tau = loaded.payload.torque(arm,q,zero,zero,mass)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    response = beam.response(arm,props,(q,zero,zero),mass,tau,elbow)
    return dict(holding_nm=tau.tolist(),torque_nm=float(max(abs(tau))),stress_pa=response["peak_stress_pa"],
                displacement_m=response["tip_displacement_m"],elbow_residual_nm=response["elbow_projection_error_nm"])


def summarize(rows, limits, mode):
    result = {}
    for key in KEYS:
        observations = []
        for row in rows:
            if mode=="dynamic":
                for witness in row["dynamic"]:
                    val = witness["requested_peak_nm"] if key=="torque_nm" else witness[key]
                    observations.append((val,row["tick"],witness["side"]))
            else:
                observations.append((row[mode][key],row["tick"],None))
        value,tick,side = max(observations,key=lambda obs:obs[0])
        exceed = sorted({t for v,t,s in observations if v>limits[key]})
        result[key] = dict(maximum=value,tick=tick,side=side,exceeding_ticks=exceed)
    return result


def audit():
    report = loaded.replay.DYNAMICS.paired.bundle.pinned(SOURCE,SHA)
    arm = loaded.assembly()
    if (loaded.digest(arm.model_dump(mode="json"))!=report["design_sha256"] or report["payload_kg"]!=.125
        or report["tcp_offset_m"]!=[0.,0.,0.] or report["periods"]!=[[24,36,60],[8],[20]]):
        raise ValueError("Design, load or clock mismatch")
    protocol = report["protocol"]
    limits = {k:protocol[p] for k,p in zip(KEYS,("torque_cap_nm","stress_limit_pa","displacement_limit_m"))}
    props = loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    states = {}
    for stage in report["stages"]:
        trace = stage["run"]["trace"]
        phase_start = round(stage["start_s"]*protocol["control_hz"])
        for row in trace:
            tick = row["tick"]+phase_start
            state = states.get(tick)
            q = np.array(row["q_rad"])
            if state is None:
                state = dict(tick=tick,time_s=tick/protocol["control_hz"],q_rad=q.tolist(),
                             pose_sha256=loaded.digest([report["design_sha256"],q.tolist()]),source_rows=[],dynamic=[],
                             empty=static_at(arm,props,elbow,q,0.),loaded=static_at(arm,props,elbow,q,report["payload_kg"]))
                states[tick] = state
            elif state["q_rad"]!=q.tolist():
                raise ValueError("Discontinuous stage boundary")
            state["source_rows"].append([stage["stage"],row["tick"]])
        for witness in stage["beam"]["samples"]:
            i,side = witness["tick"],witness["side"]
            j = i-int(side=="left")
            cmd = trace[j]["command"]
            states[phase_start+i]["dynamic"].append(dict(stage=stage["stage"],side=side,command_tick=phase_start+j,
                requested_nm=cmd["requested_nm"],applied_nm=cmd["applied_nm"],
                requested_peak_nm=max(map(abs,cmd["requested_nm"])),applied_peak_nm=max(map(abs,cmd["applied_nm"])),
                stress_pa=witness["stress_pa"],displacement_m=witness["displacement_m"]))
    rows = list(states.values())
    return dict(schema="daedalus.detour_loaded_gravity.v1",source_sha256=SHA,
                **{k:report[k] for k in ("design_sha256","reference_sha256","policy_sha256","goals_m","periods","deadlines_s","tcp_offset_m")},
                payloads_kg=[0.,report["payload_kg"]],source_route_eligible=report["route_eligible"],
                control_hz=protocol["control_hz"],limits=limits,rows=rows,
                summary={mode:summarize(rows,limits,mode) for mode in ("empty","loaded","dynamic")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
