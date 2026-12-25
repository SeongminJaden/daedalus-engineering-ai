"""Sampled normal-force servo on the pinned, local one-axis compliant TCP model."""
import json
import math
from . import embodiment_tcp_spring_contact as passive

SHA = "eda48a75bf19c55628eec41213acb2f30a356079fe537a3fbb6bfb8330275602"
ARCHIVE = passive.ARCHIVE.with_name("embodiment-tcp-contact-control-v1.json")
PERIOD_S = .001
TICKS = 300
TOL_N = .03


def simulate(mass, speed, stiffness, limit, request, guarded, *, substeps=4):
    if (not all(math.isfinite(v) for v in (mass,speed,stiffness,limit,request))
            or min(mass,stiffness,limit)<=0 or min(speed,request)<0 or not isinstance(substeps,int) or substeps<1):
        raise ValueError("Invalid normal-contact inputs")
    target = min(request,.8*limit) if guarded else request
    x,v = 0.,speed
    h = PERIOD_S/substeps
    tripped = False
    peak = 0.
    work = 0.
    rows = []
    for tick in range(TICKS+1):
        sensed = stiffness*max(0.,x)
        if guarded and sensed>=limit:
            tripped = True
        command = None
        if tick<TICKS:
            raw = target + .5*(target-sensed) - 28.*v
            command = 0. if tripped else max(-3.,min(3.,raw))
        rows.append(dict(tick=tick,position_m=x,velocity_m_s=v,force_n=sensed,command_n=command,tripped=tripped))
        if command is None:
            break
        for _ in range(substeps):
            acceleration = (command-stiffness*max(0.,x))/mass
            mid_x = x + .5*h*v
            mid_v = v + .5*h*acceleration
            work += command*h*mid_v
            x += h*mid_v
            v += h*(command-stiffness*max(0.,mid_x))/mass
            peak = max(peak,stiffness*max(0.,x))
    terminal_energy = .5*mass*v*v+.5*stiffness*max(0.,x)**2
    raw_tail = max(abs(r["force_n"]-request) for r in rows[-51:])
    governed_tail = max(abs(r["force_n"]-target) for r in rows[-51:])
    return dict(request_n=request,governed_target_n=target,guarded=guarded,trip_latched=tripped,
                sampled_peak_force_n=peak,cap_pass=peak<=limit,raw_tail_max_error_n=raw_tail,
                governed_tail_max_error_n=governed_tail,raw_task_pass=raw_tail<=TOL_N and peak<=limit and not tripped,
                governed_task_pass=governed_tail<=TOL_N and peak<=limit and not tripped,
                actuator_work_j=work,energy_balance_error_j=terminal_energy-.5*mass*speed**2-work,
                samples=rows)


def audit():
    prior = passive.wall.source.radial.previous.pinned(passive.ARCHIVE,SHA)
    cases = {}
    for gauge,row in prior["cases"].items():
        m = row["effective_mass_kg"]
        cases[gauge] = dict(design_sha256=row["design_sha256"],effective_mass_kg=m,
                            passive_peak_force_n=row["impact"]["peak_force_n"],conditions={})
        for label,request in (("nominal",.75),("overload",2.)):
            cases[gauge]["conditions"][label] = {
                name:simulate(m,prior["incident_normal_speed_m_s"],prior["stiffness_n_m"],
                              prior["illustrative_force_limit_n"],request,guard)
                for name,guard in (("direct",False),("guarded",True))}
    return dict(schema="daedalus.tcp_contact_control.v1",source_sha256=SHA,posture_sha256=prior["q_sha256"],
                drive=prior["drive"],payload_kg=prior["payload_kg"],inward_unit_normal=prior["world_inward_unit_normal"],
                speed_m_s=prior["incident_normal_speed_m_s"],stiffness_n_m=prior["stiffness_n_m"],
                contact_limit_n=prior["illustrative_force_limit_n"],reference_limit_fraction=.8,
                proportional_gain=.5,velocity_gain_ns_m=28.,command_limit_n=3.,control_hz=1000,plant_hz=4000,
                duration_s=.3,settling_window_s=.05,tracking_tolerance_n=TOL_N,cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
