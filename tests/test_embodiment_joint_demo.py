import hashlib
import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator.embodiment_joint_demo import evaluate
from projects.manipulator.embodiment_pilot import _digest

FIXTURE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-joint-demo-fixture-v1.json"
PIN = "79e1d17ef4cffde70a1f104652c4d5b13fc1166a4487d7e53b72f36fd7ccf1ac"


def modified(tmp_path, change, *, resign=True):
    doc = json.loads(FIXTURE.read_bytes())
    change(doc)
    if resign:
        del doc["content_sha256"]
        doc["content_sha256"] = _digest(doc)
    path = tmp_path / "source.json"
    path.write_text(json.dumps(doc))
    return path, hashlib.sha256(path.read_bytes()).hexdigest()


def test_reference_and_paired_designs():
    result = evaluate(FIXTURE, PIN, "development")
    assert result == evaluate(FIXTURE, PIN, "development")
    rows = result["rows"]
    assert len(rows) == len({row["row_id"] for row in rows}) == 12
    for i in range(4):
        group = [r for r in rows if r["sample"] == i]
        assert len({r["pair_id"] for r in group}) == 1
        assert len({r["design_sha256"] for r in group}) == 3
        assert group[1]["design_sha256"] == result["reference_design_sha256"]
        if i == 3:
            assert all(r["status"] == "outside_joint_limits" and r["tcp_position_m"] is None
                       and r["rejected_joints"] == ["j3_elbow"] for r in group)
        else:
            assert all(r["status"] == "projected" for r in group)
            a, b, c = np.array([r["tcp_position_m"] for r in group])
            np.testing.assert_allclose((a + c) / 2, b, atol=1e-14)
            assert np.linalg.norm(c - a) == pytest.approx(.04)
    np.testing.assert_allclose(rows[4]["tcp_position_m"], [.60, .15, 0.])


def test_shuffled_columns_and_whole_trajectory_group(tmp_path):
    def shuffle(doc):
        doc["joint_names"].reverse()
        for sample in doc["samples"]:
            sample["q"].reverse()
    original = evaluate(FIXTURE, PIN, "development")
    source = modified(tmp_path, shuffle)
    other = evaluate(*source, "development")
    assert other["trajectory_group_id"] == original["trajectory_group_id"]
    assert other["rows"] == original["rows"]
    assert other["source_sha256"] != original["source_sha256"]
    relabeled = modified(tmp_path, lambda d: d.update(split="held_out"))
    assert evaluate(*relabeled, "held_out")["trajectory_group_id"] == original["trajectory_group_id"]
    assert evaluate(*relabeled, "development")["rows"] == []


@pytest.mark.parametrize("change, reason", [
    (lambda d: d["samples"][1].update(t=0), "timestamp at index 1"),
    (lambda d: d["samples"][0]["q"].__setitem__(0, float("inf")), "positions at index 0"),
    (lambda d: d["joint_names"].__setitem__(1, d["joint_names"][0]), "distinct"),
    (lambda d: d.update(reference_design_sha256="0"*64), "Reference"),
    (lambda d: d["units"].update(position="deg"), "units"),
    (lambda d: d.update(permitted_use=[]), "permission"),
    (lambda d: d["provenance"].pop("permission_basis"), "provenance"),
])
def test_invalid_files_abstain(tmp_path, change, reason):
    rejected = evaluate(*modified(tmp_path, change), "development")
    assert rejected["status"] == "rejected_source" and rejected["rows"] == []
    assert reason in rejected["reason"]


def test_independent_hashes_and_expected_split(tmp_path):
    source = modified(tmp_path, lambda d: d.update(demo_id="tampered"), resign=False)
    for result, reason in [(evaluate(*source, "development"), "Content hash"),
                           (evaluate(FIXTURE, "f"*64, "development"), "Source file hash"),
                           (evaluate(FIXTURE, PIN, "held_out"), "split mismatch")]:
        assert result["status"] == "rejected_source" and result["rows"] == []
        assert reason in result["reason"]
