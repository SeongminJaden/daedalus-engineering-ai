import json

import pytest

from projects.manipulator import embodiment_fixture_section_tracking as engine
from projects.manipulator import embodiment_riser_bracket_wall as model


def test_inconsistent_physical_and_controller_model_assignment_is_rejected():
    fb = model.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback
    fixture = fb.runner.fixture
    path = fixture.load(fb.loads.PARENT,fb.loads.PARENT_SHA)
    manifest,_ = fb.runner.cmds.qualification.assets()
    task, = (t for t in manifest["tasks"] if t["task_sha256"]==path["task_sha256"])
    _, design, arm = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    command = fb.runner.adapter(arm,task,design,fb.raw_command(path))
    with pytest.raises(ValueError,match="wall differs"):
        engine.trial((80,100,5.96),task_id=task["task_id"],prefix_updates=1,
                     command_input=dict(command,fixed_torque_wall_mm=5.94,expected_model_walls_m=[.00594]*4))


def test_exact_hollow_section_mass_and_paired_frozen_outcomes():
    fixture = model.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    row = json.loads((fixture.ROOT/"embodiment-riser-bracket-wall-v1.json").read_text())
    src = fixture.load(model.PARENT,row["parent_sha256"])
    assert row["baseline"] == src["half"]
    assert row["contrast"]["condition"] == dict(src["half"]["condition"],physical_wall_mm=5.96)
    for s,t in zip(row["sections"],(.00594,.00596),strict=True):
        area=.08*.10-(.08-2*t)*(.10-2*t)
        assert s["area_m2"]==pytest.approx(area)
        assert s["mass_kg"]==pytest.approx(2700*s["length_m"]*area)
    assert row["sections"][1]["i_x_m4"]>row["sections"][0]["i_x_m4"]
    assert row["sections"][1]["i_y_m4"]>row["sections"][0]["i_y_m4"]
    assert row["tracked_samples"]==768 and row["early_fit"]["update_index"]==49
    outcome=row["contrast"]["outcome"]
    assert outcome["rigid"]["fitted_mass_kg"]==row["early_fit"]["mass_kg"]
    assert row["forearm_mass_passes"]==[s["mass_kg"]<=row["limits"]["mass_cap_kg"] for s in row["sections"]]
    assert row["passes_all_including_mass"]==(row["forearm_mass_passes"][1] and not outcome["failure_reasons"])
