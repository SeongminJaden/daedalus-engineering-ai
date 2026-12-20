import json
import pytest
from projects.manipulator import embodiment_fixture_section_ramp as s
from projects.manipulator.embodiment_fixture_section_tracking import ramp_mass


def test_ramp_ends_at_fit_and_immediate_mode_is_exact():
    for target in (.21, .55):
        assert [ramp_mass(.5,target,i,4) for i in range(1,5)] == pytest.approx(
            [.5*(1-w)+target*w for w in (.25,.5,.75,1.)])
        assert ramp_mass(.5,target,1,1) == ramp_mass(.5,target,4,4) == target
    for invalid in (0, 1.5, True, 97):
        with pytest.raises(ValueError, match="ramp"):
            s.trial(s.SECTIONS[-1], early_ramp_updates=invalid)


def test_archive_matches_prefix_and_immediate_structure():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-ramp-v1.json").read_bytes())
    a,b=data["immediate"],data["ramp"]
    old=s.ref.frozen("embodiment-fixture-section-early-structure-v1.json",s.STRUCTURE_SHA)
    ref,=(r for r in old["cases"] if r["task_id"]==s.TASK and r["velocity_phase"]==.5)
    assert a["structure"]==ref["structure"]
    assert a["prefix_sha256"]==b["prefix_sha256"] and a["prefix_count"]==b["prefix_count"]==98
    assert a["sample_count"]==b["sample_count"]==768
    assert a["run"]["fit"]==b["run"]["fit"]
    assert b["run"]["hold_fit"]["mass_kg"]==b["run"]["fit"]["mass_kg"]
    assert a["run"]["peak_requested_nm"]!=b["run"]["peak_requested_nm"]
    for case in (a,b):
        assert case["run"]["status"]=="completed"
        assert len(case["run"]["clip_counts"])==6
        assert 0<=case["structure"]["peaks"]["specified_support"]["tick"]<768
