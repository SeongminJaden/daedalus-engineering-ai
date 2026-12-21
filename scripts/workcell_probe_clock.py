"""Bound acquisition error and construct paired hidden-interruption traces."""
import json
import math

from scripts.workcell_probe_abstain import archive, classify, BREAK_MS

PARENT = "7090536a755e261849ca33441f1b8c3391859343be67c61394ca08d327c25e2c"


def trial(duration,hz,error):
    period = 1000/hz
    if not 0<=error<period/2:
        raise ValueError("Clock uncertainty permits reordering")
    # Drop the scheduled tick at the midpoint. Delay positive ticks and
    # advance negative ticks to maximize the unobserved central interval.
    n = math.ceil(duration/2/period)+2
    ticks = [i*period for i in range(-n,n+1) if i]
    actual = [t+math.copysign(error,t) for t in ticks]
    def trace(gap):
        return [(t,gap/2<=abs(a)<=duration/2) for t,a in zip(ticks,actual,strict=True)]
    full,split = trace(0),trace(BREAK_MS)
    width = 2*(period+error)
    return dict(hz=hz,error_ms=error,max_gap_ms=width,
                interruption_visible_all_phases=width<BREAK_MS-1e-10,
                identical_samples=full==split,
                nominal_split_label=classify(split),
                bounded_split_label=classify(split,error_ms=error),
                bounded_full_label=classify(full,error_ms=error),
                central_actual_ms=actual[n-1:n+1])


def study():
    prior = archive("workcell-web-400-probe-abstain.json",PARENT)
    if prior["minimum_break_ms"]!=BREAK_MS:
        raise ValueError("Changed minimum break")
    duration = archive("workcell-web-400-probe-timestamps.json",prior["parent_sha256"])["duration_ms"]
    return dict(schema="daedalus.probe_clock.v1",parent_sha256=PARENT,duration_ms=duration,
                cases=[trial(duration,hz,e) for hz in (1200,1250,1500) for e in (0,.15,.2,.25)],
                scope="One lost midpoint tick. Recorded times are scheduled times. Actual times "
                "move outward by the error bound. Visibility assumes a complete observation "
                "window around an open 2 ms interruption and at most one lost tick.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
