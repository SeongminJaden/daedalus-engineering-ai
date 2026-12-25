"""Select from three fixed force-reference ceilings on a pinned finite delay grid."""
import json
from . import embodiment_tcp_contact_delay as delay

SHA = "9f9b48be39df0437b5f8c0bbb9a6cf0917a5b83bbb4bda56f6643e2aca4e07d7"
ARCHIVE = delay.ARCHIVE.with_name("embodiment-tcp-delay-governor-v1.json")
CEILINGS_N = (.90,1.05,1.20)
WALLS = ("3.5","4.0")
REQUESTS_N = {"nominal":.75,"overload":2.}


def evaluate(mass, protocol, request, ceiling, latency):
    """Limit the input to the unchanged guarded controller; score the original request separately."""
    if ceiling not in CEILINGS_N or latency not in delay.DELAYS_MS:
        raise ValueError("Unregistered ceiling or delay")
    # Keep the source's exact floating-point representation of its 80% ceiling.
    bound = protocol["reference_limit_fraction"]*protocol["contact_limit_n"] if ceiling==1.20 else ceiling
    run = delay.simulate(mass,protocol["speed_m_s"],protocol["stiffness_n_m"],protocol["contact_limit_n"],
                         min(request,bound),True,delay_ticks=latency)
    trace = run.pop("samples")
    error = max(abs(r["force_n"]-request) for r in trace[-51:])
    return dict(run,request_n=request,ceiling_n=ceiling,delay_ms=latency,raw_tail_max_error_n=error,
                raw_task_pass=error<=delay.TOL_N and run["cap_pass"] and not run["trip_latched"],
                trace_sha256=delay.parent.passive.wall.source.digest(trace))


def select(rows):
    """Choose the largest tested ceiling satisfying the original nominal and governed overload tasks."""
    roster = {(w,d,c,label) for w in WALLS for d in delay.DELAYS_MS for c in CEILINGS_N for label in REQUESTS_N}
    indexed = {(r["wall_mm"],r["delay_ms"],r["ceiling_n"],r["condition"]):r for r in rows}
    if set(indexed)!=roster or len(rows)!=len(roster):
        raise ValueError("Incomplete or duplicated eligibility roster")
    def choose(delays):
        feasible = []
        for c in CEILINGS_N:
            group = [indexed[w,d,c,label] for w in WALLS for d in delays for label in REQUESTS_N]
            if all(r["cap_pass"] and not r["trip_latched"] and r["governed_task_pass"]
                   and (r["condition"]!="nominal" or r["raw_task_pass"]) for r in group):
                feasible.append(c)
        return dict(feasible_ceilings_n=feasible,largest_passing_ceiling_n=max(feasible,default=None))
    return dict(by_delay_ms={str(d):choose([d]) for d in delay.DELAYS_MS},all_tested_delays=choose(delay.DELAYS_MS))


def audit():
    source = delay.parent.passive.wall.source
    parent = source.radial.previous.pinned(delay.ARCHIVE,SHA)
    rows = []
    for gauge in WALLS:
        arm = parent["cases"][gauge]
        for latency in delay.DELAYS_MS:
            for label,request in REQUESTS_N.items():
                reference, = [r for r in arm["runs"] if r["controller"]=="guarded" and
                              r["delay_ms"]==latency and r["condition"]==label]
                for ceiling in CEILINGS_N:
                    outcome = evaluate(arm["effective_mass_kg"],parent["protocol"],request,ceiling,latency)
                    if ceiling==1.20 and any(outcome[k]!=v for k,v in reference.items() if k in outcome):
                        raise ValueError("Unchanged governor lost source parity")
                    rows.append(dict(outcome,condition=label,wall_mm=gauge,design_sha256=arm["design_sha256"],
                                     parent_guarded_trace_sha256=reference["trace_sha256"]))
    return dict(schema="daedalus.tcp_delay_governor.v1",parent_sha256=SHA,protocol=parent["protocol"],
                ceilings_n=CEILINGS_N,delays_ms=delay.DELAYS_MS,rows=rows,selection=select(rows))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
