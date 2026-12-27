import pytest

from scripts import review_app_bound_workcell_fit as study
from scripts.check_complex_workcell_bore_resolution import PINS
from tests.test_app_bound_workcell_pair import fixture


def test_unclosed_session_never_reaches_fit(monkeypatch):
    monkeypatch.setattr(study, "screen", lambda *a: pytest.fail("Unbound fit reviewed"))
    args = list(fixture())
    args[2]["b"] += b" "
    result = study.review(*args, max_delta_um=1)
    assert result["status"] == "review_required"
    assert result["fit"] is None and "cloud_hash_mismatch:b" in result["blockers"]
    assert not result["spending_authorized"]


def test_bound_fit_preserves_failure_and_unknown(monkeypatch):
    cases = [dict(file=name, source_sha256=sha, output_sha256="a" * 64,
                  unresolved_nodes=[], changed_decisions=0, maximum_absolute_delta_um=0.5)
             for name, sha in PINS.items()]
    bound = dict(schema="daedalus.app_bound_workcell_pair.v1", status="declared_bound",
                 blockers=[], comparison=dict(schema="daedalus.app_workcell_pair_review.v1", cases=cases))
    monkeypatch.setattr(study, "bind_pair", lambda *a: bound)
    assert study.review(None, None, None, {}, None, None, None, 1)["status"] == "within_sampled_caps"
    cases[0]["unresolved_nodes"] = ["bushing-0-0"]
    assert study.review(None, None, None, {}, None, None, None, 1)["status"] == "unresolved"
    cases[1]["changed_decisions"] = 1
    assert study.review(None, None, None, {}, None, None, None, 1)["status"] == "failed"
    with pytest.raises(ValueError):
        study.review(None, None, None, {}, None, None, None, float("nan"))
