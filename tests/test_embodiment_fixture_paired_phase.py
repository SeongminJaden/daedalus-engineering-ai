import json
import pytest

from projects.manipulator.embodiment_fixture_paired_phase import design_difference
from projects.manipulator.embodiment_fixture_slope_tracking import ROOT, TASK, nominal_cell


def test_nominal_command_selection_uses_requested_design():
    def cell(role,mass):
        return dict(role=role,task_id=TASK,payload_kg=mass,status="evaluated")
    rows=[cell("candidate",.5),cell("baseline",.55),cell("baseline",.5)]
    assert nominal_cell(rows,.5,role="baseline") is rows[-1]
    assert nominal_cell(rows,.5) is rows[0]
    with pytest.raises(ValueError):
        nominal_cell(rows[:2],.5,role="baseline")


def test_comparison_rejects_same_design_and_preserves_noncompletion():
    r=dict(task_sha256="t",mode="task_jacobian",design_sha256="A",status="failed")
    with pytest.raises(ValueError):
        design_difference(r,r)
    assert design_difference(r,dict(r,design_sha256="B")) is None


def test_history_matching_is_within_design():
    study=json.loads((ROOT/"embodiment-fixture-paired-phase-v1.json").read_bytes())
    arms=study["arms"]
    assert arms["baseline"]["matched_raw_history_sha256"]!=arms["candidate"]["matched_raw_history_sha256"]
    for r in arms.values():
        assert r["zero"]["fit"]["raw_history_sha256"]==r["half"]["fit"]["raw_history_sha256"]
        assert r["zero"]["updates"]==r["half"]["updates"]==192
    for k in ("zero","half"):
        assert study["baseline_minus_candidate"][k]==design_difference(arms["baseline"][k],arms["candidate"][k])
