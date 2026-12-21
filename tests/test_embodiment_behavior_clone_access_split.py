import json
import numpy as np
from projects.manipulator import embodiment_behavior_clone_access_split as m


def test_pause_remains_fixed_if_confirmed_early(monkeypatch):
    _,_,pair,_,_,arm,_=m.model.source.matched.inputs()
    q=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    def block(arm,state,*args):
        return state,[],[],dict(requested_headroom_nm=10.,clipped_updates=0,termination="complete")
    monkeypatch.setattr(m.replay,"phase",block)
    _,poses,pause=m.fixed_pause(arm,(q,np.zeros(6)),q,4,0.,20)
    assert len(poses)==21
    assert pause["dwell"]["first_confirmed_s"]==12/48


def test_input_hash_clock_and_compared_controls():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-access-split-v1.json").read_text())
    m.fb.bc.verify(doc)
    old=m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    assert doc["pause_ticks"]+doc["move_ticks"]==old["pre_task_ticks"]
    for hz,row in doc["rates_hz"].items():
        assert row["initial_state_sha256"]==old["rates_hz"][hz]["initial_state_sha256"]
        pause=row["pause"]
        assert len(pause["trace"])==21 and pause["dwell"]==m.matched.settled.rule.dwell(pause["trace"])
        assert row["task"]["sample_count"]==73 and len(row["task"]["knot_checks"]["errors_m"])==4
        assert row["task"]["knot_checks"]==m.matched.settled.knot_checks(row["task"]["knot_errors"])
        assert row["whole_cycle"]==m.matched.envelope([row["move"],pause,row["task"]])
        assert row["comparisons"]["move_136"]["task_minus_control"]==m.replay.prior.difference(row["task"],old["rates_hz"][hz]["task"])
