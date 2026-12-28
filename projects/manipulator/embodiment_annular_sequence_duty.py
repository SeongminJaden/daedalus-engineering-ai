"""Joint-side torque duty of two indexes around their observed station return."""
import json
import math

from . import embodiment_annular_return_duty as prior

io = prior.io
SECOND = ("embodiment-annular-second-index-v1.json",
          "4677a4b8adc32b626d3c4e280deb376f62ae8118aa299952f0fc9f9d5a2c72fa")
ARC = ("embodiment-annular-arc-replay-v1.json",
       "81afe0cd0d95bb988ab609763ee944aa599dc7c085882dbda29640bfdb3ba333")


def verify(phase, start, ticks):
    r = phase["run"]
    trace = r["trace"]
    if (set(phase["checks"]) != prior.duty.work.dataset.choice.index.GATES
            or not all(phase["checks"].values()) or io.digest(trace) != r["trace_sha256"]
            or prior.state(trace[0]) != start or len(trace) != ticks+1
            or any(row["tick"] != i or row["time_s"] != i/32 for i,row in enumerate(trace))
            or trace[-1]["command"] is not None or any(row["command"] is None for row in trace[:-1])):
        raise ValueError("Invalid phase trace, clock, gates or achieved handoff")
    ref = [dict(time_s=row["time_s"], reference_q_rad=row["reference_q_rad"]) for row in trace]
    if io.digest(ref) != r["source_reference_sha256"]:
        raise ValueError("Invalid reference digest")
    return prior.state(trace[-1])


def chain(first, ret, second):
    if len(first["segments"]) != 4 or len(second["segments"]) != 4:
        raise ValueError("Expected four knots per index")
    state = first["start"]
    for phase in first["segments"]:
        state = verify(phase, state, 16)
    if (state != first["terminal_state"] or ret["start"] != state or ret["station_release"] != first["start"]
            or ret["predecessor_trace_sha256"] != first["segments"][-1]["run"]["trace_sha256"]):
        raise ValueError("Changed first index or return origin")
    state = verify(ret, state, 64)
    if (second["start"] != state or second["return_trace_sha256"] != ret["run"]["trace_sha256"]
            or second["design"] != ret["design"]):
        raise ValueError("Wrong second index origin")
    for a,b in zip(first["segments"],second["segments"],strict=True):
        if (a["goal_m"] != b["goal_m"] or a["run"]["trace_sha256"] != b["source_trace_sha256"]
                or a["run"]["source_reference_sha256"] != b["run"]["source_reference_sha256"]):
            raise ValueError("Different index reference")
        state = verify(b,state,16)
    if state != second["terminal"]:
        raise ValueError("Incorrect final state")


def summarize(runs, limits):
    commands = [r["command"] for run in runs for r in run["trace"][:-1]]
    applied = list(zip(*(c["applied_nm"] for c in commands),strict=True))
    requested = list(zip(*(c["requested_nm"] for c in commands),strict=True))
    axes = []
    for i,(a,q,cap) in enumerate(zip(applied,requested,limits,strict=True)):
        energy = math.fsum(t*t for t in a)/32
        rms = math.sqrt(energy/(len(commands)/32))
        axes.append(dict(axis=i+1, integral_nm2_s=energy,rms_nm=rms,peak_abs_applied_nm=max(map(abs,a)),
                         peak_abs_requested_nm=max(map(abs,q)),original_margin_nm=cap-rms,
                         tighter_margin_nm=.995*cap-rms))
    return dict(duration_s=len(commands)/32,trace_ids=[run["trace_sha256"] for run in runs],axes=axes,
                failed_original=[a["axis"] for a in axes if a["original_margin_nm"]<0],
                failed_tighter=[a["axis"] for a in axes if a["tighter_margin_nm"]<0])


def report(root=io.ROOT):
    sources=(SECOND,ARC,prior.RETURN,prior.BASE)
    new,ring,returned,base=[io.read(root,*source) for source in sources]
    if (new["sources"][ARC[0]]!=ARC[1] or new["sources"][prior.RETURN[0]]!=prior.RETURN[1]
            or any(returned[k]!=v for k,v in new["protocol"].items())):
        raise ValueError("Unmatched source protocol")
    caps=base["limits_nm"]
    cases={}
    for arm,second in new["cases"].items():
        first,ret=ring["cases"][arm],returned["cases"][arm]
        chain(first,ret,second)
        initial=[s["run"] for s in first["segments"]]
        prefix=initial+[ret["run"]]
        observed=summarize(prefix+[s["run"] for s in second["segments"]],caps)
        reset=summarize(prefix+initial,caps)
        cases[arm]=dict(design=ret["design"],observed=observed,reset_counterfactual=reset,
                        rms_difference_nm=[a["rms_nm"]-b["rms_nm"] for a,b in zip(observed["axes"],reset["axes"])],
                        reset_state_mismatch={k:max(abs(x-y) for x,y in zip(first["start"][k], second["start"][k]))
                                              for k in prior.FIELDS})
    return dict(schema="daedalus.annular-sequence-duty.v1",sources=dict(sources),limits_nm=caps,cases=cases,
                scope="Six seconds from first index start. RMS uses applied torque held across each 1/32 s interval. "
                      "Peak magnitudes use applied and requested command samples. Counterfactual replaces the "
                      "last index with the original first trace after an instantaneous imposed state reset. "
                      "Reset torque, commissioning, setup, arbor, idle, electrical and thermal loads excluded.")


if __name__ == "__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
