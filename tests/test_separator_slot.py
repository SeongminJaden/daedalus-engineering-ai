import json
import pytest

from scripts.separator_slot import DATA, DENSE_M, control, study
from scripts.separator_sampling import sample, control as shift


def test_symmetric_expansion_evades_center_check():
    blob = control()
    result = study(blob)
    assert sample(blob)["cables"]["cable-4"]["dense_section_max_mm"] < .00001
    assert json.loads(json.dumps(result)) == json.loads((DATA/"separator-slot-control-v1.json").read_bytes())
    for name,row in result["cables"].items():
        enlarged = name == "cable-4"
        assert row["candidate_max_mm"] == pytest.approx(6.3 if enlarged else 6,abs=.00001)
        for g in row["openings"]:
            assert g["clear_to_blocked"] == (len(DENSE_M) if enlarged else 0)
            assert g["blocked_to_clear"] == 0


def test_slot_depends_on_span_not_center():
    for b in [(DATA/"jacket-separator-001.glb").read_bytes(),shift()]:
        assert all(g["clear_to_blocked"] == g["blocked_to_clear"] == 0
                   for row in study(b)["cables"].values() for g in row["openings"])
