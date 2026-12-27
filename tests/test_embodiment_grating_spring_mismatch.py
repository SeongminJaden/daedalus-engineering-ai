import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_cap_plunger_transfer
from projects.manipulator import embodiment_grating_spring_mismatch as study


def test_selection_tracks_sign_and_ignores_holds():
    rows = [dict(id=[0,"motion",0],other_nm=0.,shoulder_nm=4.,coefficient_m2=.01),
            dict(id=[0,"end"],other_nm=0.,shoulder_nm=400.,coefficient_m2=-.01)]
    assert study.adverse_factor(rows,100.)[1]==.95
    rows[0]["coefficient_m2"]=-.01
    assert study.adverse_factor(rows,100.)[1]==1.05
    with pytest.raises(ValueError):
        study.adverse_factor(rows[1:],100.)


def test_paired_mismatch_trace():
    path = os.environ.get("GRATING_MISMATCH_REPORT")
    d = json.loads(Path(path).read_text()) if path else study.audit()
    control = study.io.pinned(study.CONTROL)
    assert d["plant_rate_factor"]==.95
    for c,b in zip(d["cases"],control["cases"],strict=True):
        r,old = c["run"],b["run"]
        assert c["donor"]==b["donor"] and c["nominal_trace_sha256"]==old["trace_sha256"]
        assert study.io.digest(r["trace"])==r["trace_sha256"]
        assert r["trace"][0]["command"]==old["trace"][0]["command"]
        assert r["trace"][1]["q_rad"]!=old["trace"][1]["q_rad"]
        for s in r["trace"]:
            assert s["reference_q_rad"]==old["trace"][s["tick"]]["reference_q_rad"]
            assert s["plant_assist_nm"]==pytest.approx(d["plant_rate_factor"]*s["controller_assist_nm"])
        assert r["passed"]==all(r["checks"].values())
        assert r["checks"]["requested"]==(r["peak_requested_nm"]<=d["caps"]["requested_torque_nm"])
