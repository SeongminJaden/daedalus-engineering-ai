import json

import pytest

from projects.manipulator import embodiment_annular_arbor_dataset as dataset


def test_roundtrip_group_and_shared_execution_counts(tmp_path):
    doc = dataset.export()
    path = tmp_path / "export.json"
    path.write_text(json.dumps(doc))
    assert dataset.read_dataset(path) == doc
    assert len(doc["episodes"]) == 6
    assert len(doc["traces"]) == 16
    group = doc["group"]["id"]
    assert {r["group_id"] for r in doc["episodes"].values()} == {group}
    assert {r["group_id"] for r in doc["traces"].values()} == {group}
    for arm in doc["designs"]:
        ep, seg = [doc["option_episodes"][f"{arm}/{k}"] for k in ("endpoint", "segmented")]
        assert ep["arbor"] == seg["arbor"]
        assert doc["episodes"][ep["annular"]]["setup_traces"] == doc["episodes"][seg["annular"]]["setup_traces"]
        assert doc["episodes"][ep["arbor"]]["metrics"]["arc_m"] is None
    for key, trace in doc["traces"].items():
        assert key == dataset.io.digest(trace["samples"])
    with pytest.raises(ValueError, match="group"):
        dataset.read_dataset(path, role="training")


@pytest.mark.parametrize("change", ["split", "arm", "policy", "trace", "choice", "null"])
def test_reader_rejects_altered_evidence(tmp_path, change):
    doc = dataset.export()
    episode = next(r for r in doc["episodes"].values() if r["task"] == "arbor")
    if change == "trace":
        next(iter(doc["traces"].values()))["samples"][-1]["q_rad"][0] += .001
    elif change == "choice":
        doc["decisions"]["precise_pair_torque_reserve"]["selected"] = "145.462_mm/segmented"
    elif change == "null":
        episode["metrics"]["arc_m"] = 0
    else:
        episode[{"split": "group_id", "arm": "arm_sha256", "policy": "policy_sha256"}[change]] = "changed"
    path = tmp_path / "altered.json"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError, match="pinned"):
        dataset.read_dataset(path)
