import pytest
from projects.manipulator import embodiment_grating_holder_transfer as study


def test_choice_and_geometry_seal_precede_inference(monkeypatch):
    def forbidden(*_):
        pytest.fail("Registration called policy inference")
    monkeypatch.setattr(study.strip.prior,"infer",forbidden)
    receipt,p,*_ = study.prepare()
    assert receipt == study.io.pinned(study.DECISIONS)["selection"]
    assert p["choice_sha256"] == receipt["sha256"]
    assert [tuple(c["xyz_mm"]) for c in p["cells"]] == list(study.CORNERS)
    assert p["selected_goal_m"] == [.460,.145,.135] and p["cells"][0]["historical_goal_gap_m"] > .035


def test_no_physical_success_inferred_from_commands(monkeypatch):
    def forbidden(*_args,**_kwargs):
        pytest.fail("Withheld command launched a plant")
    monkeypatch.setattr(study.strip.cap.loaded,"movement",forbidden)
    report = study.audit()
    seal = report["selection"]["body"]
    rows = report["target"]["rows"]
    assert len(rows) == 2
    for wall,row in zip(("3.59","3.61"),rows,strict=True):
        assert row["start"] == seal["handoffs"][wall]["start"]
        method = row["methods"]["isotropic"]
        assert method["status"] == "forecast_withheld" and method["physical_passed"] is None
        w = row["executions"][method["execution"]]
        assert w["ik"]["position_status"] == "reached" and w["run"] is None
        assert w["forecast"]["margins"]["torque_nm"] < 0 and w["forecast"]["margins"]["stress_pa"] < 0
    for ctx,s in report["scores"].items():
        assert s["frozen"] == seal["decisions"][ctx]["selected"]
        assert not s["oracle_complete"] and s["mass_regret_kg"] is None
        assert s["status"] == ("abstained" if s["frozen"] is None else "unassessed")
