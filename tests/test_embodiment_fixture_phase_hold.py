from copy import deepcopy
import json
import pytest

from projects.manipulator import embodiment_fixture_phase_hold as study
from projects.manipulator.embodiment_fixture_wrench import ROOT, frozen
from projects.manipulator.embodiment_hold_dwell import dwell


def test_transfer_identity_and_phase_routing(monkeypatch):
    zero=frozen("embodiment-fixture-live-phase-v1.json",study.CANDIDATE_SHA)["zero"]
    altered=deepcopy(zero)
    altered["at_2s"]["position_base_m"][0]+=1e-9
    with pytest.raises(ValueError):
        study.verify_transfer(zero,altered)
    monkeypatch.setattr(study,"case",lambda mode,**kw:kw)
    for phase,fn in ((0.,study.estimate_delayed),(.5,study.fit_shifted)):
        assert study.trial(phase)==dict(early_fit=(48,fn),include_hold=True)


def test_hold_uses_complete_original_48hz_samples():
    d=json.loads((ROOT/"embodiment-fixture-phase-hold-v1.json").read_bytes())
    old=frozen("embodiment-fixture-live-phase-v1.json",study.CANDIDATE_SHA)
    for key,r in zip(("zero","half"),d["cases"],strict=True):
        study.verify_transfer(old[key],r)
        assert [s["tick"] for s in r["hold_samples"]]==list(range(96,193))
        assert r["updates"]==384 and r["hold_samples"][0]["position_base_m"]==r["at_2s"]["position_base_m"]
        assert r["criterion"]==dwell(r["hold_samples"]) and r["hold_samples"][-1]==r["at_4s"]
