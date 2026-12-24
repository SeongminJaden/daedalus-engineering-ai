import json

import numpy as np
import pytest
from projects.manipulator import embodiment_shelf_clone_preparation as study


def test_exact_static_reproduction_and_no_dynamics(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("No trajectory integration or policy inference in positional interpolation")
    monkeypatch.setattr(study.roster.prior.sequence.loaded,"phase",forbidden)
    monkeypatch.setattr(study.roster.prior.first.source.prior,"issue",forbidden)
    r=study.audit()
    assert (json.dumps(r,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert r["start"]["global_tick"]==107
    assert [row["tick"] for row in r["start"]["rejected_earlier"]]==list(range(107))
    assert all(row["failed"] for row in r["start"]["rejected_earlier"])
    assert any(r["start"]["recorded_qd_rad_s"]) and r["dynamic_replay"] is None


def test_endpoints_and_independent_interior_stock_witness():
    r=json.loads(study.ARCHIVE.read_bytes())
    g=json.loads(study.GRAVITY.read_bytes())
    roster=json.loads(study.roster.ARCHIVE.read_bytes())
    endpoint,=[x for x in roster["rows"] if x["name"]==roster["selected"]]
    start=g["rows"][107]
    rows=r["rows"]
    assert len(rows)==33 and rows[0]["load"]==start["loaded"] and rows[-1]["load"]==endpoint["static"]
    assert rows[0]["passes"] and rows[-1]["passes"] and not r["all_samples_pass"]
    assert r["failed_indices"]==list(range(8,19))
    for row in rows:
        assert row["checks"]["holding"] and row["checks"]["stress"] and row["checks"]["displacement"]
    k=15
    q=(np.array(start["q_rad"])*(32-k)+np.array(endpoint["ik"]["retarget_q_rad"])*k)/32
    np.testing.assert_allclose(q,rows[k]["q_rad"],atol=1e-15)
    seq=study.roster.prior.sequence
    measure=seq.sites.short.schedule.stock_evaluator(seq.loaded.assembly())
    pairs=measure(dict(tick=k,q_rad=q.tolist()))["pairs"]
    overlap,=[p for p in pairs if p["status"]=="positive_material_overlap"]
    assert overlap["pair"]==["base_column","forearm"]
    assert overlap["common_volume_mm3"]==pytest.approx(rows[k]["failed_pairs"][0]["common_volume_mm3"],abs=1e-6)
