import hashlib
import json
import numpy as np
import pytest
from physics.dynamics.equations import inverse_dynamics
from projects.manipulator import embodiment_clone_gain_static_choice as sim


@pytest.fixture(scope="module")
def path(tmp_path_factory):
    p=tmp_path_factory.mktemp("gain")/"source.json"
    p.write_text(json.dumps(sim.source.study(),sort_keys=True,indent=2,allow_nan=False)+"\n")
    return p


def test_reproduction_grouping_and_six_axis_witness(path):
    d=sim.study(path,max_torque_nm=4.,max_stress_pa=100000.,max_tip_m=.5e-6)
    raw=(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="959686a5f2fa50ecab39a33ae58593745bc5471c22c68d42aec6f2be9ae59928"
    assert len(d["options"])==36 and sum(o["assessed"] for o in d["options"])==57
    assert sum(len(o["rows"])-o["assessed"] for o in d["options"])==60
    long=next(o for o in d["options"] if (o["anchor"],o["design"],o["method"])==("long","long","adapted"))
    arm=sim.source.panel.prior._changed_forearm_length(sim.source.panel.prior.build_arm(),.02)
    for r in long["rows"]:
        m=r["mechanics"]
        expected=inverse_dynamics(arm,m["q_rad"],np.zeros(6),np.zeros(6),2700.)
        np.testing.assert_allclose(m["signed_holding_nm"],expected,rtol=0,atol=1e-9)
        assert m["elbow_projection_error_nm"] < 1e-8
    panel=next(g for g in d["groups"] if g["group"]=="independent_panel")
    assert panel["eligible"]==[dict(design=n,method="teacher") for n in ("short","nominal","long")]


def test_threshold_equality_missing_and_tightened():
    rows=[dict(mechanics=dict(peak_abs_holding_nm=3.,peak_root_stress_pa=95000.,
                              peak_tip_displacement_m=.46e-6,goal_error_m=.001))]
    assert sim.classify(rows,1,.001,(3.,95000.,.46e-6))["status"]=="pass"
    assert sim.classify(rows,1,.001,(3.,95000.,.4e-6))["status"]=="fail"
    assert sim.classify(rows,1,.001,(3.,None,.46e-6))["status"]=="unassessed"
    blocked=sim.classify([{"mechanics":None}],1,.001,(3.,95000.,.46e-6))
    assert blocked["status"]=="fail" and blocked["peak_abs_holding_nm"] is None


def test_source_tampering_and_fk_mismatch(path,tmp_path):
    bad=tmp_path/"changed.json"
    bad.write_bytes(path.read_bytes()+b" ")
    with pytest.raises(ValueError,match="hash"):
        sim.load(bad)
    arm=sim.source.panel.prior.build_arm()
    with pytest.raises(ValueError,match="FK"):
        sim.response(arm,sim.beam.section(arm),dict(q_rad=[0.]*6,goal_error_m=0.),[0.]*3)
