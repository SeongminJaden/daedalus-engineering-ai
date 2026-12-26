import json

import numpy as np
from core.assembly import joint_torques
from projects.manipulator import embodiment_stepped_gravity_correction as study


def test_exact_regeneration():
    text = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert (text + "\n").encode() == study.ARCHIVE.read_bytes()


def test_gravity_delta_and_unchanged_nominal_controller():
    data = json.loads(study.ARCHIVE.read_bytes())
    donor = study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(), -.02)
    plant, nominal = [study.source.transfer.wall.section_arm(donor, (40,80,w)) for w in (3.9,4.)]
    baseline = study.source.radial.previous.pinned(study.prior.ARCHIVE, data["baseline_sha256"])
    first = data["movement"]["trace"][0]
    q = np.array(first["q_rad"])
    expected_bias = joint_torques(plant, q, 2700.) - joint_torques(nominal, q, 2700.)
    cmd = first["command"]
    np.testing.assert_allclose(cmd["gravity_correction_nm"], expected_bias, atol=1e-12)
    np.testing.assert_array_equal(study.correction(nominal, nominal, q), np.zeros(6))
    control = baseline["movement"]["trace"][0]["command"]
    np.testing.assert_allclose(cmd["requested_nm"], control["requested_nm"]+expected_bias, atol=1e-12)
    for phase in (data["movement"],data["hold"]):
        for row in phase["trace"][:-1]:
            cmd = row["command"]
            assert max(map(abs, cmd["gravity_correction_nm"])) <= study.BIAS_LIMIT_NM
            np.testing.assert_array_equal(cmd["applied_nm"],np.clip(cmd["requested_nm"],-4.,4.))


def test_state_chain_and_unchanged_gates():
    data = json.loads(study.ARCHIVE.read_bytes())
    baseline = study.source.radial.previous.pinned(study.prior.ARCHIVE, data["baseline_sha256"])
    state = data["folded_start"]
    for key in ("movement","hold"):
        phase = data[key]
        assert set(phase["checks"]) == set(baseline[key]["checks"])
        assert phase["source_reference_sha256"] == baseline[key]["source_reference_sha256"]
        gates = study.prior.rivet.commission.commission.MOTION_GATES if key=="movement" else phase["checks"]
        state = study.prior.advance(phase, state, gates)
    assert data["release"] == state
    assert all(not row["passed"] for row in data["baseline"])
    assert data["mark_status"] == ("unassessed" if state else "blocked") and data["mark_run"] is None
