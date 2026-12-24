"""Bounded dynamic folded-rest preparation to two archived zero-velocity policy starts."""
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_selected_section_replay as task

SHA = "304e7fc2af7eeacbd3a77a0632696f1c36ecef4a717eac56d7850c6c25e7b47e"
ARCHIVE = task.ARCHIVE.with_name("embodiment-arch-commissioning-dynamics-v1.json")
TICKS = (16,32,64)
Q_LIMIT = .005
SPEED_LIMIT = .05


def run(arm,measure,start,end,goal,ticks,limits):
    physics = task.prior.physics
    refs = [dict(time_s=i/32,reference_q_rad=physics.loaded.reference([start,end],[ticks],i)[0].tolist())
            for i in range(ticks+1)]
    sim,beam = physics.loaded.phase(arm,np.array(start),np.zeros(6),[start,end],[ticks],goal,refs,limits)
    trace = sim["trace"]
    stock = [measure(row) for row in trace]
    failed = [dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    last = trace[-1]
    error = float(max(abs(np.subtract(last["q_rad"],end))))
    speed = float(max(abs(np.array(last["qd_rad_s"]))))
    complete = sim["completed"] and last["tick"]==ticks
    verified = dict(**beam["checks"],deadline=complete,unclipped=sim["clipped_commands"]==0,
                    travel=sim["stop"] is None,stock=not failed and all(len(s["pairs"])==10 for s in stock),
                    terminal_joint=complete and error<=Q_LIMIT,terminal_speed=complete and speed<=SPEED_LIMIT)
    return dict(ticks=ticks,deadline_s=ticks/32,reference_sha256=task.wall.parent.bc._digest(refs),
                checks=verified,handoff_eligible=all(x is True for x in verified.values()),
                terminal_joint_error_rad=error,terminal_peak_speed_rad_s=speed,
                initial=trace[0],terminal=last,stop=sim["stop"],clip_count=sim["clipped_commands"],
                peak_requested_nm=max(max(map(abs,r["command"]["requested_nm"])) for r in trace if r["command"]),
                peak_applied_nm=max(max(map(abs,r["command"]["applied_nm"])) for r in trace if r["command"]),
                beam_peaks=beam["peaks"],trace_sha256=task.wall.parent.bc._digest(trace),
                sampled_stock_sha256=task.wall.parent.bc._digest(stock),failed_pairs=failed,
                min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),sample_count=len(trace))


def audit():
    pin=task.prior.source.pinned
    work=pin(task.ARCHIVE,SHA)
    prep=pin(task.rest.ARCHIVE,task.SHA)
    if work["sources"][task.rest.ARCHIVE.name]!=task.SHA or work["adapted_sha256"]!=prep["policy_sha256"] or (
        work["payload_kg"],work["kp"],work["kd"],work["control_hz"],work["plant_hz"])!=(.125,36,12,32,256):
        raise ValueError("Mismatched policy, load or clock")
    cases={}
    for name,delta in (("short",-.02),("nominal",0.)):
        donor=work["cases"][name]
        record=prep["cases"][name]
        selected=record["options"][record["selected"]]
        start,end=selected["start_rad"],selected["end_rad"]
        original=task.wall.parent.bc._changed_forearm_length(task.wall.parent.bc.build_arm(),delta)
        arm=task.wall.section_arm(original,(40,80,3.5))
        if (record["selected"]!=donor["selection"] or not selected["summary"]["sampled_pass"]
            or end!=donor["initial_q_rad"] or task.wall.properties(arm)!=donor["properties"]
            or forward_kinematics(arm,end).tool_position().tolist()!=donor["initial_tcp_m"]):
            raise ValueError("Incompatible design or preparation endpoints")
        measure=task.prior.physics.schedule.stock_evaluator(arm)
        runs=[run(arm,measure,start,end,donor["initial_tcp_m"],n,work["limits"]) for n in TICKS]
        cases[name]=dict(design_sha256=donor["properties"]["design_sha256"],target_q_rad=end,
                         target_tcp_m=donor["initial_tcp_m"],start_q_rad=start,runs=runs)
    return dict(schema="daedalus.arch_commissioning_dynamics.v1",sources={task.ARCHIVE.name:SHA,task.rest.ARCHIVE.name:task.SHA},
                joint_endpoint_limit_rad=Q_LIMIT,terminal_speed_limit_rad_s=SPEED_LIMIT,cases=cases,
                **{k:work[k] for k in ("limits","task","adapted_sha256","payload_kg","kp","kd","control_hz","plant_hz")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
