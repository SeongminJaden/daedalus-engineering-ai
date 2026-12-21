import json
import math

import numpy as np

from projects.manipulator import embodiment_behavior_clone_midpoint as m


def test_midpoint_second_order_with_held_forcing(monkeypatch):
    calls = []
    torque = np.array([.3])
    def oscillator(arm,q,v,tau,density):
        calls.append(tau)
        return tau-q
    monkeypatch.setattr(m.ref.fb,"forward_dynamics",oscillator)
    errors=[]
    for n in (8,16):
        q,v=np.array([1.3]),np.array([0.])
        for _ in range(n):
            q,v=m.ref.fb.midpoint_step(None,q,v,torque,1/n)
        errors.append(math.hypot(q[0]-(.3+math.cos(1)),v[0]+math.sin(1)))
    assert 3.9 < errors[0]/errors[1] < 4.1
    assert len(calls)==2*(8+16) and all(t is torque for t in calls)


def test_clock_and_decisions_preserved():
    doc=json.loads((m.ref.fb.bc.ROOT/"embodiment-behavior-clone-midpoint-v1.json").read_text())
    m.ref.fb.bc.verify(doc)
    parent=m.ref.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    endpoints=[]
    for i,hz in enumerate(doc["plant_hz"]):
        values={}
        for name,runs in doc["runs"].items():
            r=runs[i]
            assert r["plant_dt_s"] == 1/hz
            assert r["passes"] == all(r["checks"].values())
            assert [s["time_s"] for s in r["samples"]] == [s["time_s"] for s in parent["new_runs"][name][i]["samples"]]
            values[name]=r["endpoint_goal_error_m"]*1e6
        endpoints.append((hz,values))
    assert m.ref.compare(endpoints)[0] == doc["successive_refinement"]
