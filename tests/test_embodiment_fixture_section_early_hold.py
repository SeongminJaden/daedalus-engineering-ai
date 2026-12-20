import json
import pytest
from projects.manipulator import embodiment_fixture_section_early_hold as s


def test_reject_changed_transfer_and_late_input():
    control=dict(fit={"mass_kg":.54},at_2s={},transfer_position_rms_m=.01,transfer_orientation_rms_rad=.02)
    run=dict(**control,hold_fit=dict(mass_kg=.54))
    s.verify(run,control,"a","a")
    with pytest.raises(ValueError,match="Transfer"):
        s.verify(run,control,"a","b")
    run["hold_fit"]["late_fit"]={}
    with pytest.raises(ValueError,match="early"):
        s.verify(run,control,"a","a")


def test_frozen_comparator_and_unchanged_transfer():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-early-hold-v1.json").read_bytes())
    controls=[s.ref.frozen("embodiment-fixture-section-hold-mass-v1.json",s.FIRST)["reference"]["run"],
              s.ref.frozen("embodiment-fixture-section-estimator-v1.json",s.SECOND)["run"]]
    for cell,control in zip(d["cases"],controls,strict=True):
        assert cell["blend"]["at_4s"]==control["at_4s"]
        assert cell["early_only"]["at_2s"]==control["at_2s"]
        assert cell["early_only"]["hold_fit"]==dict(status="retained_early",mass_kg=control["fit"]["mass_kg"])
