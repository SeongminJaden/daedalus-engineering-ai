import pytest
from projects.manipulator import embodiment_drive_calibrated_encoder as study


def test_sealed_transfer_restores_radial_only(monkeypatch):
    def unexpected(*args,**kwargs):
        pytest.fail("Frozen comparison cannot fit a policy or run a plant")
    monkeypatch.setattr(study.adapter,"fit",unexpected)
    monkeypatch.setattr(study.adapter.regression,"fit",unexpected)
    monkeypatch.setattr(study.enc.route.drain.loaded.timed.prior.mass_plant,"movement",unexpected)
    r=study.report()
    a,b=r["cases"].values()
    assert a["start_sha256"]!=b["start_sha256"]
    for case in (a,b):
        rows=case["rows"]
        assert {k for k,v in rows.items() if v["status"]=="static_pass"}=={"adapted_radial"}
        for k,v in rows.items():
            assert v["dynamic_outcome"] is None
            if k!="adapted_radial":
                assert [g for g,c in v["endpoint"]["checks"].items() if not c]==["position"]
        assert rows["adapted_regression"]["command_error_m"] < rows["frozen_regression"]["command_error_m"]


def test_abstention_never_produces_ik():
    row=study.evaluate_command(None,None,None,None,None,None,None,None,None)
    assert row["status"]=="abstained" and row["ik"] is row["endpoint"] is row["dynamic_outcome"] is None
