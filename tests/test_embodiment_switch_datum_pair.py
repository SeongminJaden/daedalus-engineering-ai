import math
import pytest


def test_historical_exclusion_preempts_policy_and_physics(monkeypatch):
    from projects.manipulator import embodiment_switch_datum_pair as study
    def forbidden(*args,**kwargs):
        pytest.fail("Excluded fixture reached inference or dynamics")
    monkeypatch.setattr(study.cap.indicator.previous,"infer",forbidden)
    monkeypatch.setattr(study.cap.loaded,"movement",forbidden)
    report=study.audit()
    assert report["protocol_sha256"] == study.io.digest(report["protocol"])
    assert report["protocol"]["goal_m"] == [.410,.209,.052]
    assert report["spacing"]["historical_gap_m"] == math.dist([.410,.209,.052],[.420,.206,.050])
    assert report["spacing"]["historical_gap_m"] < .02 and report["spacing"]["train_gap_m"] > .004
    assert report["selected_wall_mm"] is None
    assert len({r["release_sha256"] for r in report["rows"]})==2
    for r in report["rows"]:
        assert r["status"]=="excluded" and r["training_request_gap_m"]>=.004
        assert r["action"] is None and r["run"] is None and r["assessment"]["passed"] is None


def test_historical_bank_mutation_refused(monkeypatch):
    from projects.manipulator import embodiment_switch_datum_pair as study
    old=study.cap.indicator.previous.history
    def altered(*args):
        hist=old(*args)
        return [list(hist[0])+[(10.,10.,10.)],hist[1]]
    monkeypatch.setattr(study.cap.indicator.previous,"history",altered)
    with pytest.raises(ValueError,match="historical exclusion bank"):
        study.registry()
