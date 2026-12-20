import json
from copy import deepcopy
import pytest
from projects.manipulator import embodiment_fixture_section_estimator as s


def test_reject_different_early_observations_or_timing():
    previous=s.ref.frozen("embodiment-fixture-section-hold-v1.json",s.HOLD_SHA)["run"]
    for key in ("update_index","raw_history_sha256"):
        altered=deepcopy(previous)
        altered["fit"][key]=None
        with pytest.raises(ValueError):
            s.compare(previous,altered)


def test_new_archive_and_independent_blend_calculation():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-estimator-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-hold-v1.json",s.HOLD_SHA)
    run=d["run"]
    assert d["paired"]==s.compare(old["run"],run)
    assert d["estimator_section_mm"]==old["plant_predictor_and_torque_section_mm"]
    assert run["fit"]["mass_kg"]!=old["run"]["fit"]["mass_kg"]
    if run["hold_fit"]:
        assert run["hold_fit"]["mass_kg"]==(run["fit"]["mass_kg"]+run["hold_fit"]["late_fit"]["mass_kg"])/2
    assert d["assessment"]==s.assess(run,old["physical_payload_kg"])
