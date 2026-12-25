import hashlib
import json

import numpy as np
import pytest

from projects.manipulator import embodiment_rail_axis_adapter as study


def test_training_only_and_reflection_parents():
    train = study.learned.adapter.training()
    with pytest.raises(ValueError, match="training fixture"):
        study.fit(dict(train, split="development"))
    model, records, added = study.fit(train)
    parents = {study.source.digest(r): r for r in records[:-12]}
    assert (len(parents), len(records), len(added)) == (48, 60, 12)
    assert model["records_sha256"] == study.source.digest(records)
    for row in added:
        group = [parents[h] for h in row["parents_sha256"]]
        assert len(group) == 4
        for field in ("delta_mm", "label_m"):
            np.testing.assert_allclose(np.mean([p[field] for p in group], axis=0), row[field], atol=1e-14)
        with pytest.raises(ValueError, match="overlap"):
            study.learned.verify_disjoint(records, np.array(row["delta_mm"])/1000, np.zeros(3))


def test_gate_keeps_abstentions_and_preserves_existing_commands():
    model, _, _ = study.fit(study.learned.adapter.training())
    nothing = dict(command_m=None)
    for target in ([0., 0., 0.], [0., .1, 0.]):
        assert study.learned.infer(nothing, model, np.zeros(3), target)["command_m"] is None
    issued = study.learned.infer(nothing, model, np.zeros(3), [0., .024, 0.])
    np.testing.assert_allclose(issued["command_m"], [0., .024, 0.], atol=1e-14)
    assert study.learned.infer(issued, model, np.zeros(3), [0., .024, 0.]) is issued


def test_exact_archive_and_same_command_state_trace_reuse(monkeypatch):
    def unexpected_simulation(*args):
        pytest.fail("All four source states and commands match exactly")
    monkeypatch.setattr(study.edge, "execute", unexpected_simulation)
    report = study.audit()
    packed = (json.dumps(report, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()
    assert packed == study.ARCHIVE.read_bytes()
    reference = study.rail.ARCHIVE.read_bytes()
    assert hashlib.sha256(reference).hexdigest() == report["source_rail_sha256"]
    controls = json.loads(reference)["cases"]
    for drive, case in report["cases"].items():
        assert case["original_policy_only_statuses"] == ["abstained", "blocked"]
        assert case["original_entry"]["command_m"] is None
        assert case["adapted_passes"] == case["supervised_source_passes"] == 2
        first, second = case["legs"]
        assert case["start_sha256"] == study.source.digest(first["start"])
        assert second["start"] == {k:first["outcome"]["run"]["trace"][-1][k] for k in study.rail.STATE}
        for row, old, branch in zip(case["legs"], controls[drive]["legs"], ("axis_augmented_linear","octant_linear")):
            actual = row["outcome"]
            assert actual["reused_physics"] and actual["decision"]["branch"] == branch
            assert actual["decision"]["command_m"] == old["outcome"]["decision"]["command_m"]
            assert row["start"] == old["start"]
            assert study.source.digest(actual["run"]["trace"]) == old["outcome"]["run"]["trace_sha256"]
