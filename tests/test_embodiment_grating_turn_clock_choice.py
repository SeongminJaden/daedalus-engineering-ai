import pytest
from projects.manipulator import embodiment_grating_turn_clock_choice as study


def test_joint_decisions_and_missing_design_cell():
    d = study.evidence()
    assert study.select(d,2.)["selected"] is None
    decision = study.select(d,2.5)
    assert decision["selected"] == dict(active_turns=23,ticks=80)
    assert [o["simulation"] for o in decision["options"]] == ["failed","passed","failed","unknown"]
    assert decision["options"][-1]["missing_donors"] == sorted(d["donors"])
    d["rows"][23][80].pop()
    assert study.select(d,2.5)["selected"] is None


def test_unobserved_and_tamper_fail_closed(tmp_path):
    for src in (study.clocks.SHORT,study.clocks.LONG):
        (tmp_path / src[0]).symlink_to(study.clocks.ROOT / src[0])
    (tmp_path / study.WEAK[0]).write_text("{}")
    with pytest.raises(ValueError,match="digest"):
        study.evidence(tmp_path)
