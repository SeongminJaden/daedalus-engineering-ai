import json
import numpy as np
from projects.manipulator import embodiment_fixture_section_tracking as engine
from projects.manipulator import embodiment_riser_bracket_compensation as model


def test_first_command_adds_only_requested_bias_and_uses_predicted_state():
    tracking = model.structure.tracking
    fb = tracking.adapter.prior.gravity.attachment.sampled.feedback
    fixture = fb.runner.fixture
    manifest, _ = fb.runner.cmds.qualification.assets()
    path = fixture.load(fb.loads.PARENT,fb.loads.PARENT_SHA)
    task, = (t for t in manifest["tasks"] if t["task_sha256"] == path["task_sha256"])
    _, design, arm = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    cmd = fb.runner.adapter(arm,task,design,fb.raw_command(path))
    def run(inp):
        torques = []
        engine.trial((80,100,5.94),prefix_updates=1,task_id=task["task_id"],command_input=inp,
                     plant_sample=lambda i,sub,q,v,a,tau:torques.append(tau.copy()))
        return torques[0]
    original = run(cmd)
    bias = np.linspace(.0001,.0006,6)
    seen = []
    def extra(model,q,v):
        seen.append((q.copy(),v.copy()))
        return np.zeros((6,6)),bias
    changed = run(dict(cmd,torque_addition=extra))
    assert len(seen)==1
    np.testing.assert_array_equal(seen[0][0],path["q_rad"][0])
    np.testing.assert_array_equal(seen[0][1],np.zeros(6))
    np.testing.assert_allclose(changed-original,bias,atol=1e-15)


def test_archive_retains_both_verdicts_and_structural_controls():
    fb = model.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback
    fixture = fb.runner.fixture
    archive = json.loads((fixture.ROOT/"embodiment-riser-bracket-compensation-v1.json").read_bytes())
    old = fixture.load(model.PARENT,archive["parent_sha256"])
    assert archive["uncompensated"]["failure_reasons"] == old["rigid_failures"] == ["tracking"]
    assert archive["uncompensated"]["pose_sha256"] == old["pose_sha256"]
    assert archive["plant_bracket_calls"] == 4*archive["structural_samples"]
    live = archive["compensated"]
    assert live["rigid"]["updates"] == archive["torque_model_updates"]
    assert live["max_joint_wrench_residual_nm"] < 1e-11
    assert live["status"] == ("fail" if live["failure_reasons"] else "pass")
    assert live["rigid_checks"]["tracking"] == (live["rigid"]["transfer_rms_m"]<=archive["limits"]["tracking_cap_m"])
    assert ("displacement_pass" in live["failure_reasons"]) == (live["peak_displacement_m"]>archive["limits"]["displacement_limit_m"])
