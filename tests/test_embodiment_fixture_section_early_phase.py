import json
import pytest
from projects.manipulator import embodiment_fixture_section_early_phase as s


def test_unsupported_origin_and_matched_geometry(monkeypatch):
    with pytest.raises(ValueError,match="origin"):
        s.trial(s.SECTIONS[-1],velocity_phase=1.)
    def simulate(dims, **kw):
        assert dims==s.SECTIONS[-1] and kw["velocity_phase"]==.5
        assert kw["predictor_uses_plant"] and kw["estimator_uses_plant"] and kw["torque_uses_plant"]
        return kw["retain_early_mass"]
    monkeypatch.setattr(s,"trial",simulate)
    assert s.run_cell(("panel_rows-01",True))[0]
    assert not s.run_cell(("panel_rows-01",False))[0]


def test_paired_estimator_windows_and_score_clocks():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-early-phase-v1.json").read_bytes())
    zero=s.ref.frozen("embodiment-fixture-section-early-hold-v1.json",s.ZERO_SHA)
    for c,z in zip(d["cases"],zero["cases"],strict=True):
        assert c["task_id"]==z["task_id"] and c["identical_transfer_samples"]==384
        b,e=c["blend"],c["early_only"]
        assert e["at_2s"]==b["at_2s"] and b["fit"]==e["fit"]
        assert b["fit"]["raw_history_sha256"]==z["early_only"]["fit"]["raw_history_sha256"]
        assert b["hold_fit"]["mass_kg"]==.5*(b["fit"]["mass_kg"]+b["hold_fit"]["late_fit"]["mass_kg"])
        assert e["hold_fit"]["mass_kg"]==e["fit"]["mass_kg"]
