import pytest
from projects.manipulator import embodiment_ak70_short_link_120g as trial


@pytest.mark.parametrize("stop", ["movement","hold"])
def test_failure_blocks_queries_and_preserves_payload(stop,monkeypatch):
    base=trial.io.pinned(trial.arbor.SHORT)
    calls=[]
    def injected(arm,controller,stock,start,target,goal,ticks,rotor,prep,*,mass):
        assert arm is controller and mass==.120
        phase="movement" if not calls else "hold"
        calls.append(phase)
        r=base["commissioning"][phase]["run"].copy()
        assert r["trace"][0]["q_rad"]==start["q_rad"]
        if phase==stop:
            r["peak_requested_nm"]=base["plan"]["caps"]["requested_torque_nm"]+1
        return r
    monkeypatch.setattr(trial.loaded.enc.route.drain.loaded.timed.prior.mass_plant,"movement",injected)
    monkeypatch.setattr(trial.loaded.cube.adapter,"predict",lambda *args:pytest.fail("queried before qualified release"))
    r=trial.report()
    assert r["release"] is None and r["commissioning"][stop]["failures"]==["requested_torque_nm"]
    assert len(calls)==(1 if stop=="movement" else 2)
    assert all(v==dict(status="blocked_commissioning",run=None,checks=None) for v in r["tasks"].values())
    assert r["plan"]["reset"]==base["plan"]["reset"]
