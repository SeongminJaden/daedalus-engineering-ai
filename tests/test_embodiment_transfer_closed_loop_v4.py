import json

from projects.manipulator import embodiment_transfer_closed_loop_extension as ext
from projects.manipulator import embodiment_transfer_closed_loop_v4 as v4


def test_requests_only_fourth_pair(monkeypatch):
    monkeypatch.setattr(v4, "extend", lambda version, digest: (version, digest))
    assert v4.study() == (4, "3cddad6a89295612446e22c64203261b7452459b016612d59223170ad0c82636")


def test_cumulative_lower_wall_archive():
    manifest, protocol = ext.runner.cmds.qualification.assets()
    parent = ext.runner.fixture.load("embodiment-transfer-closed-loop-v3.json", v4.PARENT_SHA)
    path = ext.runner.fixture.ROOT / "embodiment-transfer-closed-loop-v4.json"
    archive = json.loads(path.read_bytes())
    ext.validate(manifest, protocol, archive, 4)
    assert archive["parent_sha256"] == v4.PARENT_SHA
    assert archive["cases"][:6] == parent["cases"]
    assert archive["development_parity"] == parent["development_parity"]
    assert archive["added_cases"] == 2 and archive["executed_cases"] == 8
    assert all((r["status"] == "unexecuted") == (r["physical_wall_mm"] != 5.94) for r in archive["roster"])
    condition = dict(assignment="torque_only", physical_wall_mm=5.94, predictor_and_estimator_wall_mm=5.92,
                     torque_wall_mm=5.94, velocity_phase=.5)
    control = ext.runner.fixture.load(ext.runner.evidence.CONTROL,protocol["source_sha256"][ext.runner.evidence.CONTROL])
    for zero, half in zip(parent["cases"][-2:], archive["cases"][-2:], strict=True):
        assert half["condition"] == condition and half["task_sha256"] == zero["task_sha256"]
        trial = half["trial"]
        if zero["trial"]["prefix_count"] == trial["prefix_count"] == 98:
            assert trial["prefix_sha256"] == zero["trial"]["prefix_sha256"]
        reasons = ext.runner.evidence.cell(-20, trial, control)["failure_reasons"]
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons.append("unassessed_payload_estimate")
        assert half["failure_reasons"] == reasons
        assert half["status"] == ("fail" if reasons else "pass")
