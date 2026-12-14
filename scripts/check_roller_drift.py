"""Bounded linear drift in a forward sweep and a synthetic return pass."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import linprog


def fit(series,times,limit,drift):
    """All amplitudes in ppm of nominal applied load per sensor."""
    y,x = np.asarray(series),np.asarray(times)
    if (x.shape!=y.shape or x.ndim!=1 or len(x)<2 or not np.isfinite([x,y]).all()
            or np.max(abs(x))>1 or not np.isfinite([limit,drift]).all() or min(limit,drift)<0):
        raise ValueError("Expected paired finite data, normalized times and nonnegative bounds")
    # y is the difference of two outer differences divided by four.
    # bias + slope*x fits y with |bias| + |slope| + jitter <= limit.
    model = np.column_stack((np.ones(len(x)),x))
    errors = np.column_stack((np.vstack((model,-model)),-np.ones(2*len(x))))
    budget = [[a,b,1] for a in (-1,1) for b in (-1,1)]
    lp = linprog([0,0,1],np.vstack((errors,budget)),np.r_[y,-y,[limit]*4],
                 bounds=[(None,None),(-drift,drift),(0,None)],
                 options={"primal_feasibility_tolerance":1e-10,"dual_feasibility_tolerance":1e-10})
    if not lp.success:
        raise ValueError(lp.message)
    bias,slope,jitter = lp.x
    return dict(bias_ppm=bias,half_swing_ppm=slope,jitter_ppm=jitter)


def study(data):
    archive = json.loads((data/"workcell-web-400-roller-bias.json").read_text())
    budget = archive["channel_error"]*1e6
    rows = []
    for r in archive["rows"]:
        y = np.array(r["web_minus_source_outer_difference"])*250000
        x = np.linspace(-1,1,len(y))
        back = np.r_[y,y[-2::-1]]
        for drift in (10.,30.):
            rows.append(dict(phase=r["phase"],max_half_swing_ppm=drift,
                             endpoints=fit(y[[0,-1]],[-1,1],budget,drift),
                             forward=fit(y,x,budget,drift),
                             round_trip=fit(back,np.linspace(-1,1,len(back)),budget,drift)))
    return dict(job=archive["job"],center=archive["center"],channel_budget_ppm=budget,rows=rows)


if __name__ == "__main__":
    print(json.dumps(study(Path("docs/physical_ai")),indent=2,allow_nan=False))
