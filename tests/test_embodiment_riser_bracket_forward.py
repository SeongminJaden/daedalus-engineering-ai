import json

import numpy as np

from projects.manipulator import embodiment_riser_bracket_forward as model


def test_mass_columns_by_unit_acceleration_and_velocity_independence():
    fb = model.prior.gravity.attachment.sampled.feedback
    _, _, arm = next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0] == "candidate")
    local = model.prior.gravity
    bracket = fb.runner.fixture.load(local.PARENT,local.PARENT_SHA)["cases"]["nominal"]
    q = np.array([.3,.4,-.85,.2,.6,-.1])
    v = np.array([-.4,.1,.7,.2,-.1,.6])
    M, bias = model.bracket_terms(arm,q,v,bracket)
    slow_M, slow_bias = model.bracket_terms(arm,q,0*v,bracket)
    np.testing.assert_array_equal(slow_M, M)
    assert np.linalg.norm(bias-slow_bias) > 1e-7
    for i, basis in enumerate(np.eye(arm.dof)):
        torque = model.prior.increment(arm,q,v,basis,bracket).sum(axis=0)
        np.testing.assert_allclose(M[:,i], torque-bias, atol=1e-16)
    np.testing.assert_allclose(M,M.T,atol=1e-17)
    assert np.linalg.eigvalsh(M)[0] >= -1e-17


def test_frozen_archive_round_trip_and_coverage():
    fixture = model.prior.gravity.attachment.sampled.feedback.runner.fixture
    row = json.loads((fixture.ROOT/"embodiment-riser-bracket-forward-v1.json").read_bytes())
    parent = fixture.load(model.PARENT, row["parent_sha256"])
    assert row["samples"] == parent["sample_count"] == 396
    assert row["payload_kg"] == parent["payload_kg"] == .55
    assert row["gravity_world_m_s2"] == [0,-9.80665,0]
    assert row["minimum"]["added_eigenvalue_kg_m2"]["value"] >= -1e-14
    assert row["minimum"]["augmented_eigenvalue_kg_m2"]["value"] > 0
    assert row["prescribed_peak_parity"]
    assert row["maximum"]["alternate_acceleration_bias_residual_nm"]["value"] < 1e-11
    assert row["maximum"]["recovered_acceleration_error_rad_s2"]["value"] < 1e-8
