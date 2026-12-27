import json

import pytest

from projects.manipulator import embodiment_frame_ik_dataset as dataset


def test_grouped_roundtrip_and_outcomes():
    doc = dataset.export()
    dataset.validate(json.loads(dataset.fmt.encode(doc)))
    rows = doc["records"]
    assert len(rows) == 18 and len(doc["short_source_executions"]) == 3
    assert {r["condition"]["group_id"] for r in rows} == {doc["group_id"]}
    assert all(r["dynamic_outcome"] is None and r["dynamic_trace_id"] is None for r in rows)
    assert sum(r["endpoint"]["passed"] for r in rows) == 3
    assert all(r["condition"]["recipient"] == "short" and r["condition"]["ik_iteration_budget"] == 70
               for r in rows if not r["failed_gates"])


@pytest.mark.parametrize("change", ["split", "outcome", "seed", "duplicate"])
def test_resigned_tamper_rejected(change):
    doc = dataset.export()
    row = doc["records"][0]
    if change == "split":
        doc["split"] = "independent_holdout"
    elif change == "outcome":
        row["dynamic_outcome"] = True
    elif change == "seed":
        row["condition"]["seed_q_rad"][0] += .1
    else:
        doc["records"][-1] = row
    del doc["content_sha256"]
    doc["content_sha256"] = dataset.fmt.digest(doc)
    with pytest.raises(ValueError, match="pinned evidence"):
        dataset.validate(doc)
