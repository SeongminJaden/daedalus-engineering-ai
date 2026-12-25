import json
import pytest
from projects.manipulator import embodiment_bracket_wall_choice as study


def test_archive_regeneration_without_training(monkeypatch):
    def forbidden(*args):
        pytest.fail("No fitting on evaluation")
    monkeypatch.setattr(study.ancestor,"fit",forbidden)
    report=study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_route_identity_and_measured_budget_witnesses():
    d=json.loads(study.ARCHIVE.read_text())
    assert d["goals"]==[[.4421,.1908,.0251],[.4619,.1713,.0268]]
    for c in d["cases"].values():
        first,second=c["legs"]
        if second["run"] is not None:
            for k in study.rail.STATE:
                assert first["run"]["trace"][-1][k]==second["run"]["trace"][0][k]==c["handoff"][k]
        observed=[r["run"] for r in c["legs"] if r["run"]]
        assert c["peak_stress_pa"]==max(r["stress_pa"] for r in observed)
        assert c["peak_requested_nm"]==max(r["peak_requested_nm"] for r in observed)
    for name,limits in study.BUDGETS.items():
        assert study.select(d["cases"],*limits)==d["budgets"][name]


def test_no_selection_with_missing_gates_and_tight_caps():
    d=json.loads(study.ARCHIVE.read_text())
    assert study.select(d["cases"],0.,0.)["selected"] is None
    for c in d["cases"].values():
        c["legs"][-1]=dict(status="passed",run={"checks":{}})
    assert study.select(d["cases"],1.,1e9)["selected"] is None
    with pytest.raises(ValueError,match="Incomplete"):
        study.select({"4.0":d["cases"]["4.0"]},1.,1e9)
