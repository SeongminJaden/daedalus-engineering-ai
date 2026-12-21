"""Phase bounds for five adjacent scheduled hits from the ball contact enclosure."""
import json
import math

from scripts.workcell_probe_entry import archive

PARENT = "1e64865e0cc5cdaab5a78776474ab701b862b8b05d8b6ba729912121ed889610"


def adjacent(length_mm, speed, hz, jitter_ms, losses):
    if (not 0 <= jitter_ms < 500/hz or speed<=0 or length_mm<0 or losses not in (0,1)):
        raise ValueError("Invalid sampling parameters")
    # A lost tick splits the guaranteed block into two runs. Nine ticks can
    # be split 4+4, while ten leave at least one run of five.
    required = 5*(losses+1)
    duration = length_mm/speed
    interior = max(0.,duration-2*jitter_ms/1000)
    ticks = math.floor(interior*hz)
    return dict(speed_mm_s=speed,hz=hz,jitter_ms=jitter_ms,losses=losses,
                guaranteed_ticks_before_loss=ticks,
                guaranteed_run=max(0,ticks//(losses+1)),
                sufficient_phase_fraction=min(1.,max(0.,interior*hz-required+1)),
                all_phase_speed_limit_mm_s=length_mm/(required/hz+2*jitter_ms/1000))


def study():
    prior = archive("workcell-web-400-probe-entry.json",PARENT)
    runs = prior["cases"]["export"]["runs"]
    if ([r["status"] for r in runs]!=["clear","unresolved","contact","unresolved","clear"]
            or any(r["status"]!="clear" for r in prior["cases"]["source"]["runs"])):
        raise ValueError("Changed contact topology")
    lower = runs[2]["end_mm"]-runs[2]["start_mm"]
    upper = runs[3]["end_mm"]-runs[1]["start_mm"]
    rows = []
    for speed in (125,250,500):
        for hz in (60,80,90,100,120,150,175,180,200):
            ideal = [adjacent(length,speed,hz,0,0)["sufficient_phase_fraction"]
                     for length in (lower,upper)]
            rows.append(dict(speed_mm_s=speed,hz=hz,ideal_phase_bounds=ideal,
                             jitter_cases=[adjacent(lower,speed,hz,.5,n) for n in (0,1)]))
    return dict(schema="daedalus.probe_sampling.v1",parent_sha256=PARENT,
                length_bounds_mm=[lower,upper],cases=rows,
                scope="Uniform clock phase at constant speed, ideal binary sphere overlap. "
                "At most one missing scheduled tick per pass breaks adjacency. Jitter fractions "
                "are sufficient phase coverage under all allowed shifts. No sensor dynamics.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
