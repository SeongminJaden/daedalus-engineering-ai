"""Contrast elapsed hit span with contiguous recorded spans under a missing tick."""
import json
import math

from scripts.workcell_probe_sampling import archive

PARENT = "9822c894f479b2a62537323b5479a0200ed986a41265c3a9c8f3634e26179fc1"
DWELL_MS = 40.
MAX_GAP_MS = 7.
PHASES = 256


def detect(samples):
    first = last = start = previous = None
    longest = 0.
    for t,hit in samples:
        if not math.isfinite(t) or (previous is not None and t<=previous):
            raise ValueError("Timestamps must increase")
        if not hit:
            start = None
        else:
            if start is None or t-previous>MAX_GAP_MS+1e-10:
                start = t
            if first is None:
                first = t
            last = t
            longest = max(longest,t-start)
        previous = t
    return dict(span=first is not None and last-first>=DWELL_MS-1e-10, contiguous=longest>=DWELL_MS-1e-10)


def replay(duration, hz, gap):
    period = 1000/hz
    results = {"span":0,"contiguous":0}
    losses = dict.fromkeys(results,0)
    for phase in range(PHASES):
        samples = []
        for i in range(-1,math.ceil(duration/period)+1):
            t = (i+(phase+.5)/PHASES)*period
            samples.append((t,0<=t<=duration and abs(t-duration/2)>=gap/2))
        clean = detect(samples)
        dropped = [detect(samples[:i]+samples[i+1:]) for i in range(len(samples))]
        for name in results:
            results[name] += int(clean[name])
            losses[name] += sum(int(outcome[name]) for outcome in dropped)
    return dict(hz=hz,clear_gap_ms=gap,clean_passes=results,loss_passes=losses,
                loss_trials=PHASES*len(samples))


def study():
    parent = archive("workcell-web-400-probe-sampling.json",PARENT)
    duration = parent["length_bounds_mm"][0]/250*1000
    return dict(schema="daedalus.probe_timestamps.v1",parent_sha256=PARENT,
                duration_ms=duration,threshold_ms=DWELL_MS,max_interval_ms=MAX_GAP_MS,
                phase_count=PHASES,cases=[replay(duration,hz,gap) for hz in (180,200,250)
                                         for gap in (0,8)],
                scope="Geometric inner duration at 250 mm/s and synthetic split control. "
                "Uniform phase midpoints. Ideal clock, each single omission including guard ticks. "
                "Counts are deterministic trial totals, not failure probabilities.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
