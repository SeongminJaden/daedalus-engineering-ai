"""Classify dwell only when the timestamps bound every admissible hidden break."""
from collections import Counter
import json
import math

from scripts.workcell_probe_timestamps import archive, detect, DWELL_MS, PHASES

PARENT = "66acc18f528e3c84f8fd431337c39c552d1316749d9a13f9486ec8c96c647e1a"
BREAK_MS = 2.


def classify(samples, minimum_break=BREAK_MS, *, error_ms=0.):
    if not math.isfinite(error_ms) or error_ms<0:
        raise ValueError("Invalid acquisition error")
    padding = 2*error_ms
    if not math.isfinite(minimum_break) or minimum_break<=0:
        raise ValueError("Expected positive minimum interruption")
    start = previous = None
    longest = 0.
    negatives = []
    for t,hit in samples:
        if not math.isfinite(t) or (previous is not None and t<=previous):
            raise ValueError("Invalid timestamp order")
        if hit:
            if start is None or t-previous+padding>=minimum_break-1e-10:
                start = t
            longest = max(longest,t-start)
        else:
            negatives.append(t)
            start = None
        previous = t
    if longest-padding>=DWELL_MS+1e-10:
        return "dwell"
    if (len(negatives)>=2 and not samples[0][1] and not samples[-1][1]
            and max(b-a for a,b in zip(negatives,negatives[1:]))+padding<DWELL_MS-1e-10):
        return "short"
    return "unknown"


def replay(duration,hz,gap):
    period = 1000/hz
    complete,loss = Counter(),Counter()
    old_passes = 0
    for phase in range(PHASES):
        samples = []
        for i in range(-2,math.ceil(duration/period)+2):
            t = (i+(phase+.5)/PHASES)*period
            samples.append((t,0<=t<=duration and abs(t-duration/2)>=gap/2))
        complete[classify(samples)] += 1
        old_passes += int(detect(samples)["contiguous"])
        for i in range(len(samples)):
            loss[classify(samples[:i]+samples[i+1:])] += 1
    return dict(hz=hz,synthetic_gap_ms=gap,complete=dict(complete),
                single_loss=dict(loss),previous_complete_accepts=old_passes)


def study():
    prior = archive("workcell-web-400-probe-timestamps.json",PARENT)
    if prior["threshold_ms"]!=DWELL_MS or prior["phase_count"]!=PHASES:
        raise ValueError("Changed timing controls")
    cases = [replay(prior["duration_ms"],hz,gap) for hz in (250,600,1200) for gap in (0,2,8)]
    return dict(schema="daedalus.probe_abstain.v1",parent_sha256=PARENT,cases=cases,
                minimum_break_ms=BREAK_MS,dwell_ms=DWELL_MS,phases=PHASES,
                scope="Ideal binary samples with two guard ticks per side. Every interruption "
                "lasts at least 2 ms by assumption. Short excludes 40 ms dwell inside the "
                "observed interval. Unknown includes near-equality and missing evidence.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
