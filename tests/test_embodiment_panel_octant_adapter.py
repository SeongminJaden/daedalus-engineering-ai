import json

import numpy as np
import pytest
from projects.manipulator import embodiment_panel_octant_adapter as study


def test_training_only_fit_and_disjointness():
    train = study.adapter.training()
    model,rows = study.fit(train)
    assert len(rows)==48 and model["augmented_sha256"]==study.source.digest(rows)
    with pytest.raises(ValueError,match="training"):
        study.fit(dict(train,split="development"))
    with pytest.raises(ValueError,match="overlap"):
        study.verify_disjoint(rows,rows[1]["goal_m"],[0.,0.,0.])
    with pytest.raises(ValueError,match="overlap"):
        study.verify_disjoint(rows,np.array(rows[1]["delta_mm"])/1000,[0.,0.,0.])


def test_frozen_precedence_and_octant_gate():
    model,rows = study.fit(study.adapter.training())
    old = dict(command_m=None)
    for row in rows:
        goal = np.array(row["delta_mm"])/1000
        predicted = study.infer(old,model,[0.,0.,0.],goal)
        np.testing.assert_allclose(predicted["command_m"],row["label_m"],atol=1e-14)
    issued = dict(command_m=[1,2,3])
    assert study.infer(issued,model,None,None) is issued
    assert study.infer(old,model,[0.,0.,0.],[.1,.1,.1])["command_m"] is None
    assert study.infer(old,model,[0.,0.,0.],[0.,0.,0.])["command_m"] is None


def test_exact_archive_and_coverage():
    report = study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert report["independent_evaluation"] is None
    for part,c in report["cases"].items():
        assert set(c["sites"])==set(study.panel.SITES)
        assert all(c["sites"][k]["reused"] for k in ("left","right"))
        group = report["adapted"]["complete_panel"]["rows"][part]
        assert group["denominator"] == 3 and group["passes"]==sum(v["status"]=="eligible" for v in c["site_summaries"].values())
        run = c["sites"]["offset"]["new_run"]["run"]
        if run:
            assert run["checks"]["tracking"]==(run["terminal_error_m"]<=.001)
