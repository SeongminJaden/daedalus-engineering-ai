import json
import numpy as np

from projects.manipulator import embodiment_fixture_section_tracking as engine
from projects.manipulator import embodiment_riser_bracket_tracking as model


def test_plant_only_changes_acceleration_at_identical_first_command():
    fb = model.adapter.prior.gravity.attachment.sampled.feedback
    fixture = fb.runner.fixture
    manifest, _ = fb.runner.cmds.qualification.assets()
    path = fixture.load(fb.loads.PARENT,fb.loads.PARENT_SHA)
    task, = (t for t in manifest["tasks"] if t["task_sha256"] == path["task_sha256"])
    _, design, arm = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    command = fb.runner.adapter(arm,task,design,fb.raw_command(path))
    gravity = model.adapter.prior.gravity
    bracket = fixture.load(gravity.PARENT,gravity.PARENT_SHA)["cases"]["nominal"]
    def run(inp):
        states = []
        engine.trial((80,100,5.94),prefix_updates=1,task_id=task["task_id"],command_input=inp,
                     plant_sample=lambda i,sub,q,v,a,tau:states.append((q,v,a,tau)))
        return states[0]
    original = run(command)
    calls = []
    def added(plant,q,v):
        calls.append(1)
        return model.adapter.bracket_terms(plant,q,v,bracket)
    augmented = run(dict(command,plant_addition=added))
    assert len(calls) == 8  # two RK4 plant steps per update
    for i in (0,1,3):
        np.testing.assert_array_equal(original[i],augmented[i])
    assert np.linalg.norm(original[2]-augmented[2]) > 1e-6


def test_frozen_comparator_and_structural_scope():
    sampled = model.adapter.prior.gravity.attachment.sampled
    fixture = sampled.feedback.runner.fixture
    row = json.loads((fixture.ROOT/"embodiment-riser-bracket-tracking-v1.json").read_text())
    old = fixture.load(sampled.PARENT,row["baseline_sha256"])
    for k,v in model.metrics(old).items():
        assert row["baseline"][k] == v
    assert row["condition"] == old["condition"]
    assert row["pose_count"] == 769 and row["rk4_bracket_calls"] == 3072
    assert row["augmented_structure_status"] == "unassessed_missing_direct_bracket_wrench"
    assert row["rigid_checks"]["tracking"] == (row["augmented"]["transfer_rms_m"] <= row["limits"]["tracking_cap_m"])
    assert set(row["rigid_failures"]) == {k for k,v in row["rigid_checks"].items() if not v}
