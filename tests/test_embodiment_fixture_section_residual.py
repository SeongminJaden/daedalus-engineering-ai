import json
import numpy as np
import pytest
from projects.manipulator import embodiment_fixture_section_residual as s


def test_base_rotation_and_opposing_displacement():
    rot=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
    r=s.score(rot,np.array([2.,0.,0.]),np.array([0.,-3.,0.]))
    assert r["combined_residual_base_m"]==[0.,-1.,0.] and r["change_in_norm_m"]==-2.


def test_hold_scores_and_timing():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-residual-v1.json").read_bytes())
    rows=d["samples"]
    assert [r["tick"] for r in rows]==list(range(384,768))
    assert d["matched_score_count"]==96 and rows[-1]["time_s"]<d["rigid_at_4s"]["time_s"]
    for mode,summary in d["comparison_48hz"].items():
        norms=[]
        for r in rows[::4]:
            combined=np.add(r["rigid_residual_base_m"],r[mode]["structural_base_m"])
            norms.append(np.linalg.norm(combined))
        assert np.sqrt(np.mean(np.square(norms)))==pytest.approx(summary["combined_rms_m"])
