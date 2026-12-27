import json
import os
from pathlib import Path
import numpy as np
import pytest
from projects.manipulator import embodiment_grating_spring_feedback as study


def test_passive_torque_remains_present_when_motor_clips():
    t = np.array([0.,4.2])
    assist = .05
    request = study.with_assist(t,1,-assist)
    assert np.allclose(study.with_assist(request,1,assist),t)
    assert study.with_assist(np.clip(request,-4,4),1,assist)[1] == pytest.approx(4.05)
    assert t.tolist()==[0.,4.2]


def test_closed_loop_witnesses():
    path = os.environ.get("GRATING_FEEDBACK_REPORT")
    d = json.loads(Path(path).read_text()) if path else study.audit()
    reference = study.io.pinned(study.mount.choice.MOTION)
    _,_,starts,_,_ = study.motion.source.prepare()
    assert len(d["cases"])==2
    for c,old,start in zip(d["cases"],reference["cases"],starts,strict=True):
        r = c["run"]
        tr = r["trace"]
        assert c["donor"]==old["donor"] and all(tr[0][k]==v for k,v in start[2].items())
        assert study.io.digest(tr)==r["trace_sha256"]
        for row in tr:
            assert row["reference_q_rad"]==old["samples"][row["tick"]]["q_rad"]
            assert row["assist_nm"]==pytest.approx(study.motion.spring.at_angle(row["q_rad"][1],d["spring"])["assist_nm"])
        assert r["passed"]==all(r["checks"].values())
        assert r["checks"]["requested"]==(r["peak_requested_nm"]<=d["caps"]["requested_torque_nm"])
        assert r["checks"]["stress"]==(r["peak_stress_pa"]<=min(d["caps"]["stress_pa"],d["limits"]["stress_limit_pa"]))
        if r["checks"]["completed"]:
            assert len(tr)==65 and len(r["beam"])==128 and tr[-1]["command"] is None
            assert r["terminal_error_m"]==tr[-1]["error_m"]
