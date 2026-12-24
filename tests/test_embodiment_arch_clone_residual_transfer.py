import json
import math

import numpy as np
import pytest
from projects.manipulator import embodiment_arch_clone_residual_transfer as study


def test_training_only_inputs_and_independent_residual_fit(monkeypatch):
    reader=study.pinned
    def training_only(path,sha):
        assert path==study.gate.data/study.bc.TRAIN
        return reader(path,sha)
    monkeypatch.setattr(study,"pinned",training_only)
    model,x=study.fit()
    assert model["training_families"]==["dogleg","terrace"] and x.shape==(288,3)
    w=np.array(study.gate.adapter.contract()["weights"])
    # The registered gain-one teacher supplies y=x on every rotation.
    augmented=np.vstack([x/np.sqrt(24),np.eye(3)*np.sqrt(study.bc.RIDGE)])
    residual=np.vstack([(x-x@w)/np.sqrt(24),np.zeros((3,3))])
    dw=np.linalg.lstsq(augmented,residual,rcond=None)[0]
    np.testing.assert_allclose(w+dw,model["weights"],rtol=0,atol=5.1e-13)


def test_exact_report_and_paired_predictions():
    r=study.audit()
    assert (json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert len(r["rows"])==6 and len({row["task_id"] for row in r["rows"]})==2
    assert len({tuple(round(v,9) for v in row["displacement_m"]) for row in r["rows"]})==3
    assert sum(row["baseline_error_m"] is not None for row in r["rows"])==2
    for row in r["rows"]:
        req=row["request"]
        assert row["adapted"]["status"]=="issued"
        assert math.dist(row["adapted"]["command_m"],req["goal_xyz"])==pytest.approx(row["adapted"]["error_m"])
        if row["baseline"]["status"]!="issued":
            assert row["baseline"]["clone_response"] is row["baseline_error_m"] is None
        else:
            assert row["adapted"]["error_m"]<row["baseline_error_m"]


def test_evaluation_family_integrity(monkeypatch):
    reader=study.pinned
    def altered(path,sha):
        data=reader(path,sha)
        if path==study.EVALUATION:
            data["rows"]=[r for r in data["rows"] if r["task"]["xyz_m"][0]!=[.45,.18,.02]]
            data=study.bc.seal({k:v for k,v in data.items() if k!="content_sha256"})
        return data
    monkeypatch.setattr(study,"pinned",altered)
    with pytest.raises(ValueError,match="Missing registered"):
        study.audit()
