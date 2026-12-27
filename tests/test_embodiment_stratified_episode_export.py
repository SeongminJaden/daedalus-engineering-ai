import copy
from collections import Counter
import json

import pytest

from projects.manipulator import embodiment_stratified_episode_export as study


def test_export_preserves_censoring_and_shared_lineage():
    doc = study.export()
    assert len(doc["records"]) == 8 and len(doc["executions"]) == 2
    assert Counter(r["status"] for r in doc["records"]) == {
        "forecast_withheld": 4, "abstained": 2, "issued": 2}
    assert {r["group_id"] for r in doc["records"]} == {doc["group_id"]}
    assert doc["training_allowed"] is False and doc["hardware_measurements"] is None
    for r in doc["records"]:
        if r["status"] == "issued":
            assert doc["executions"][r["trace_sha256"]]["passed"] is True
        else:
            assert r["trace_sha256"] is None and r["physical_passed"] is None
        if r["status"] == "forecast_withheld":
            assert r["forecast_margins"] is not None


def test_export_verifies_complete_document():
    doc = study.export()
    saved = json.loads((study.ROOT / "embodiment-stratified-episode-evidence-v1.json").read_bytes())
    study.validate(saved)
    changed = copy.deepcopy(doc)
    changed["records"][0]["physical_passed"] = True
    with pytest.raises(ValueError, match="differs"):
        study.validate(changed)
