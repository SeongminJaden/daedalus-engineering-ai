import json
import pytest

from projects.manipulator import embodiment_fixture_refit_matrix as study
from projects.manipulator.embodiment_fixture_wrench import ROOT


def test_phase_matches_at_both_updates(monkeypatch):
    monkeypatch.setattr(study,"case",lambda mode,**kwargs:kwargs)
    for role,phase in study.NEW:
        config=study.trial((role,phase))
        assert config["early_fit"]==(48,study.estimate_delayed if phase==0. else study.fit_shifted)
        assert config["hold_fit"].keywords=={"velocity_phase":phase}
        assert config["role"]==role and config["task_id"]=="panel_rows-02"
    with pytest.raises(ValueError):
        study.trial(("baseline",0.))
    with pytest.raises(ValueError):
        study.hold_fit(None,[],velocity_phase=.25)


def test_archive_covers_all_prior_holds_and_reused_result():
    d=json.loads((ROOT/"embodiment-fixture-refit-matrix-v1.json").read_bytes())
    assert {(r["role"],r["velocity_phase"]) for r in d["cases"]}=={(r,p) for r in ("baseline","candidate") for p in (0.,.5)}
    reused=study.frozen("embodiment-fixture-hold-refit-v1.json",study.REFIT_SHA)["refit"]
    assert next(r for r in d["cases"] if (r["role"],r["velocity_phase"])==("baseline",0.))["refit"]==reused
    for row in d["cases"]:
        assert row["original_transfer_verified"]
        assert row["refit"]["hold_fit"]["intervals"]==48
        assert row["refit"]["hold_fit"]["update_index"]==192
        before=row["prior_criterion"]["ever_qualified"]
        after=row["refit"]["criterion"]["ever_qualified"]
        assert (row["dwell_change"]=="lost_pass")==bool(before and not after)
