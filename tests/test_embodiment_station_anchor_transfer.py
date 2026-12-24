import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_station_anchor_transfer as experiment


def test_all_anchor_targets_fixed_before_inference(monkeypatch):
    monkeypatch.setattr(experiment.gate,"gated_infer",lambda *_: pytest.fail("Gate consulted during target choice"))
    task=experiment.anchor_tasks()
    nominal=task["anchors"]["nominal"]
    vectors=np.subtract(nominal["targets_m"],nominal["anchor_xyz_m"])
    for a in task["anchors"].values():
        np.testing.assert_allclose(np.subtract(a["targets_m"],a["anchor_xyz_m"]),vectors,rtol=0,atol=2e-16)


def test_nominal_source_parity_and_determinism():
    control=experiment.baseline.study()
    d=experiment.study()
    for r in d["rows"]:
        if r["anchor"]=="nominal":
            original=next(c for c in control["cases"] if c["design"]==r["design"])["rows"][r["station"]]
            assert original["row_id"]==r["parent_row_id"]
            assert all(r[key]==original[key] for key in ("goal_m","request","gate","clone","teacher"))
    raw=(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="738ec8db38bd5bc7091616dc26e4521d335b81ff1759df1073f1b0e876d40891"


def test_diagonal_coverage_fk_and_no_cross_anchor_selection(monkeypatch):
    calls=[]
    original=experiment.gate.adapter.infer
    def traced(req,**kwargs):
        calls.append(req["request_sha256"])
        return original(req,**kwargs)
    monkeypatch.setattr(experiment.gate.adapter,"infer",traced)
    d=experiment.study()
    assert len(calls)==9 and len(d["rows"])==27 and not d["eligible_at_every_anchor"]
    for r in d["rows"]:
        assert r["teacher"]["goal_pass"] and r["teacher"]["within_limits"]
        if r["anchor"]!=r["design"]:
            assert r["clone"] is None and r["gate"]["status"]=="abstained_outside_hull"
        else:
            assert r["gate"]["status"]=="issued" and r["clone"]["goal_pass"]
            arm=experiment.prior._changed_forearm_length(experiment.prior.build_arm(),dict(experiment.DESIGNS)[r["design"]])
            err=math.dist(forward_kinematics(arm,r["clone"]["q_rad"]).tool_position(),r["goal_m"])
            assert err==pytest.approx(r["clone"]["goal_error_m"],abs=1e-14)
