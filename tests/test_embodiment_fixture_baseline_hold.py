import json
import pytest

from projects.manipulator import embodiment_fixture_baseline_hold as study
from projects.manipulator.embodiment_fixture_wrench import ROOT, frozen
from projects.manipulator.embodiment_hold_dwell import dwell


def test_distinct_designs_and_nonqualified_dwell():
    r=dict(task_sha256="t",design_sha256="a",velocity_phase=0.,at_4s=None,status="stopped",
           criterion={"first_confirmed_s":None})
    with pytest.raises(ValueError):
        study.contrast(r,r)
    c=dict(r,design_sha256="b",criterion={"first_confirmed_s":2.25})
    result=study.contrast(r,c)
    assert result["confirmation_difference_s"] is None and result["final_baseline_minus_candidate"] is None
    with pytest.raises(ValueError):
        study.contrast(r,dict(c,velocity_phase=.5))


def test_baseline_dwell_and_transfer_replay():
    archive=json.loads((ROOT/"embodiment-fixture-baseline-hold-v1.json").read_bytes())
    original=frozen("embodiment-fixture-paired-phase-v1.json",study.FIRST_SHA)["arms"]["baseline"]
    candidate=frozen("embodiment-fixture-phase-hold-v1.json",study.CANDIDATE_HOLD_SHA)
    for key,row,control,comparison in zip(("zero","half"),archive["cases"],candidate["cases"],archive["comparisons"],strict=True):
        study.verify_transfer(original[key],row)
        assert [s["tick"] for s in row["hold_samples"]]==list(range(96,193))
        assert row["criterion"]==dwell(row["hold_samples"])
        assert study.contrast(row,control)==comparison
