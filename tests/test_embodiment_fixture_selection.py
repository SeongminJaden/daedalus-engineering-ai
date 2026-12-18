import json
import pytest
from projects.manipulator import embodiment_fixture_selection as pilot
from projects.manipulator.embodiment_tasks import ROOT


def test_selection_lock_reproduces_archive_and_uncertified_metrics_remain_unknown():
    report=pilot.study()
    assert report==json.loads((ROOT/"embodiment-fixture-selection-v1.json").read_text())
    a,b=report["options"]
    assert report["selected_role"]=="candidate" and all(r["passed"]==4 for r in (a,b))
    assert a["forearm_mass_kg"]<b["forearm_mass_kg"] and a["reference_forearm_beam"]["passes"]
    assert a["actual_path_forearm_root_stress_pa"] is None
    assert report["criteria_and_design_sha256"]==pilot.digest({k:report[k] for k in
        ("selected_design_sha256","reference_design_sha256","selection_rule","evaluation")})


def test_eligibility_before_mass_and_deterministic_ties():
    options=pilot.study()["options"]
    a,b=options
    assert pilot.choose([b,dict(a,eligible=False)])==b
    assert pilot.choose([dict(a,eligible=False),dict(b,eligible=False)]) is None
    tie=dict(b,forearm_mass_kg=a["forearm_mass_kg"],worst_transfer_position_rms_m=a["worst_transfer_position_rms_m"])
    assert pilot.choose([tie,a])==pilot.choose([a,tie])


def test_mismatched_task_evidence_rejected():
    data=pilot.frozen("embodiment-fixture-integral-stations-v1.json",pilot.REPLAY_SHA256)
    loads=pilot.frozen("embodiment-fixture-load-v1.json",pilot.LOAD_SHA256)
    role,choice,arm=next(pilot.frozen_arms())
    row=next(r for r in data["cases"] if r["role"]==role)
    row["task_sha256"]="wrong"
    with pytest.raises(ValueError,match="lineage"):
        pilot.compare(role,choice,arm,data,loads)
    data["cases"].remove(row)
    with pytest.raises(ValueError,match="Incomplete"):
        pilot.compare(role,choice,arm,data,loads)
