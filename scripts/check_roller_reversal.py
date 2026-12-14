"""Select a two-angle reversal using the job 400 synthetic force traces."""
import json
from pathlib import Path

import numpy as np

from scripts.check_roller_drift import fit


def shortest(series,threshold):
    """Minimize travel, then maximize the weakest separation across resolvable phases."""
    bounds = np.ptp(series,axis=1)/2
    active = bounds > threshold
    if not active.any():
        return None
    traces = series[active]
    for span in range(1,series.shape[1]):
        residual = abs(traces[:,span:]-traces[:,:-span])/2
        scores = residual.min(axis=0)
        i = int(scores.argmax())
        if scores[i]>threshold:
            return i,i+span
    return None


def study(data):
    ref = json.loads((data/"workcell-web-400-roller-bias.json").read_text())
    angles = ref["angles_deg"]
    phases = [r["phase"] for r in ref["rows"]]
    traces = np.array([r["web_minus_source_outer_difference"] for r in ref["rows"]])*250000
    budget = ref["channel_error"]*1e6
    cases = []
    for threshold in (3.,5.,10.,15.,20.):
        selected = shortest(traces,threshold)
        if selected is None:
            raise ValueError("No shared two-angle solution")
        i,j = selected
        rows = []
        for phase,y in zip(phases,traces):
            short = fit(y[[i,j,i]],[-1,0,1],budget,30.)
            full = fit(np.r_[y,y[-2::-1]],np.linspace(-1,1,2*len(y)-1),budget,30.)
            if (short["jitter_ppm"]>threshold)!=(full["jitter_ppm"]>threshold):
                raise ValueError("Short reversal changed classification")
            rows.append(dict(phase=phase,short_ppm=short["jitter_ppm"],full_ppm=full["jitter_ppm"],
                             separated=bool(short["jitter_ppm"]>threshold)))
        cases.append(dict(threshold_ppm=threshold,indices=[i,j,i],
                          angles_deg=[angles[i],angles[j],angles[i]],rows=rows))
    # For decreasing traces the smallest excursion is attained when
    # both A visits move up and B moves down by the full setting error.
    if not np.all(np.diff(traces,axis=1)<0):
        raise ValueError("Expected strictly decreasing traces")
    setting_cases = []
    for radius in range(5):
        lo,hi = 2*radius,len(angles)-1-2*radius
        selected = shortest(traces[:,lo:hi+1],10.)
        maximum = (traces[:,lo]-traces[:,hi])/2
        target = np.ptp(traces,axis=1)/2 > 10.
        feasible = bool((maximum[target]>10.).all())
        commands = None
        if feasible:
            i,j = selected
            commands = [angles[i+radius],angles[j+3*radius],angles[i+radius]]
        setting_cases.append(dict(radius_mdeg=radius,angles_deg=commands,
                                  best_guaranteed_ppm=maximum.tolist()))
    return dict(job=ref["job"],center=ref["center"],channel_budget_ppm=budget,
                half_swing_ppm=30.,cases=cases,setting_cases_at_10_ppm=setting_cases)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
