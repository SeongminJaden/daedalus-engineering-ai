from copy import deepcopy
import json
import pytest
from projects.manipulator import embodiment_fixture_section_hold_mass as s


def test_archived_control_and_counterfactual_history():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-hold-mass-v1.json").read_bytes())
    src=s.ref.frozen("embodiment-fixture-section-replication-v1.json",s.SOURCE)
    b,a=d["reference"],d["diagnostic_known_mass"]
    s.verify(b,a,src["heavy_estimator"]["run"])
    assert a["applied_hold_mass_kg"]==src["physical_payload_kg"]!=b["applied_hold_mass_kg"]
    altered=deepcopy(a)
    altered["entry"]["velocity_rad_s"][0]+=.01
    with pytest.raises(ValueError,match="pre-hold"):
        s.verify(b,altered,b["run"])


def test_invalid_mass_rejected_before_rollout():
    with pytest.raises(ValueError,match="override"):
        s.trial(s.SECTIONS[-1],hold_mass_override_kg=float("nan"))
