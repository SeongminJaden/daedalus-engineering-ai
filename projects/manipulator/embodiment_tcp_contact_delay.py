"""Delayed normal-force readout with an undelayed plant and velocity channel."""
import json
import math
from . import embodiment_tcp_contact_control as parent

SHA = "5496b66401982824866bc70a019e9f290b9cf65bd3476ba03972dfbdcfa5c63d"
ARCHIVE = parent.ARCHIVE.with_name("embodiment-tcp-contact-delay-v1.json")
PERIOD_S, TICKS, TOL_N = parent.PERIOD_S, parent.TICKS, parent.TOL_N
DELAYS_MS = (0, 2, 5)


def simulate(mass, speed, stiffness, limit, request, guarded, *, delay_ticks, substeps=4):
    if (not all(math.isfinite(v) for v in (mass,speed,stiffness,limit,request))
            or type(delay_ticks) is not int or delay_ticks<0 or min(mass,stiffness,limit)<=0 or min(speed,request)<0 or not isinstance(substeps,int) or substeps<1):
        raise ValueError("Invalid normal-contact inputs")
    target = min(request,.8*limit) if guarded else request
    x,v = 0.,speed
    h = PERIOD_S/substeps
    tripped = False
    peak = 0.
    work = 0.
    rows = []
    true_history = []
    first_exceedance_s = None
    for tick in range(TICKS+1):
        actual = stiffness*max(0.,x)
        true_history.append(actual)
        sensed = true_history[tick-delay_ticks] if tick>=delay_ticks else 0.
        if guarded and sensed>=limit:
            tripped = True
        command = None
        if tick<TICKS:
            raw = target + .5*(target-sensed) - 28.*v
            command = 0. if tripped else max(-3.,min(3.,raw))
        rows.append(dict(tick=tick,position_m=x,velocity_m_s=v,force_n=actual,sensed_force_n=sensed,command_n=command,tripped=tripped))
        if command is None:
            break
        for i in range(substeps):
            acceleration = (command-stiffness*max(0.,x))/mass
            mid_x = x + .5*h*v
            mid_v = v + .5*h*acceleration
            work += command*h*mid_v
            x += h*mid_v
            v += h*(command-stiffness*max(0.,mid_x))/mass
            peak = max(peak,stiffness*max(0.,x))
            if first_exceedance_s is None and peak>limit:
                first_exceedance_s = tick*PERIOD_S+(i+1)*h
    terminal_energy = .5*mass*v*v+.5*stiffness*max(0.,x)**2
    raw_tail = max(abs(r["force_n"]-request) for r in rows[-51:])
    governed_tail = max(abs(r["force_n"]-target) for r in rows[-51:])
    return dict(request_n=request,governed_target_n=target,guarded=guarded,trip_latched=tripped,
                sampled_peak_force_n=peak,cap_pass=peak<=limit,raw_tail_max_error_n=raw_tail,
                governed_tail_max_error_n=governed_tail,raw_task_pass=raw_tail<=TOL_N and peak<=limit and not tripped,
                governed_task_pass=governed_tail<=TOL_N and peak<=limit and not tripped,
                actuator_work_j=work,energy_balance_error_j=terminal_energy-.5*mass*speed**2-work,
                samples=rows,first_exceedance_s=first_exceedance_s,
                first_trip_tick=next((r["tick"] for r in rows if r["tripped"]),None))


def audit():
    source = parent.passive.wall.source
    prior = source.radial.previous.pinned(parent.ARCHIVE,SHA)
    cases = {}
    for gauge,arm in prior["cases"].items():
        runs = []
        for label,conditions in arm["conditions"].items():
            for name,baseline in conditions.items():
                for delay in DELAYS_MS:
                    run = simulate(arm["effective_mass_kg"],prior["speed_m_s"],prior["stiffness_n_m"],
                                   prior["contact_limit_n"],baseline["request_n"],baseline["guarded"],delay_ticks=delay)
                    trace = run.pop("samples")
                    if delay==0:
                        projection = {k:run[k] for k in baseline if k!="samples"}
                        projection["samples"] = [{k:v for k,v in r.items() if k!="sensed_force_n"} for r in trace]
                        if projection!=baseline:
                            raise ValueError("Zero-delay trajectory or outcome differs from pinned parent")
                    runs.append(dict(run,delay_ms=delay,condition=label,controller=name,
                                     delta_peak_from_zero_n=run["sampled_peak_force_n"]-baseline["sampled_peak_force_n"],
                                     trace_sha256=source.digest(trace)))
        cases[gauge] = dict(design_sha256=arm["design_sha256"],effective_mass_kg=arm["effective_mass_kg"],runs=runs)
    return dict(schema="daedalus.tcp_contact_delay.v1",parent_sha256=SHA,cases=cases,
                protocol={k:v for k,v in prior.items() if k not in ("schema","cases")},delays_ms=DELAYS_MS,
                force_prehistory_n=0.,velocity_delay_ms=0,scoring_force="undelayed_plant")


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
