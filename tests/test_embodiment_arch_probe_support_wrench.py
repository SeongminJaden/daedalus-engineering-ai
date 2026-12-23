import json
import pytest
from projects.manipulator import embodiment_arch_probe_support_wrench as model


def test_reproduce_paired_archive_without_inference(monkeypatch):
    monkeypatch.setattr(model.support.clone,"infer",lambda *_: pytest.fail("Unexpected policy call"))
    doc = model.study()
    root = model.support.clone.bc.ROOT
    archive = root / "embodiment-arch-probe-support-wrench-v1.json"
    assert archive.read_bytes() == (json.dumps(doc,indent=2,allow_nan=False)+"\n").encode()
    assert len(doc["rows"]) == 12
    unique = {}
    for row in doc["rows"]:
        for method,state in row["states"].items():
            thin, thick = [state["walls"][k] for k in ("2","4")]
            assert thick["design_sha256"] == row["design_sha256"]
            assert thin["design_sha256"] != thick["design_sha256"]
            for metric in model.beam.METRICS:
                assert thin["load"][metric] > thick["load"][metric] > 0
                assert thin["zero_load"][metric] == thick["zero_load"][metric] == 0
            key = (row["forearm_change_m"],row["target_sha256"],method)
            values = (state["q_sha256"],thin["load"],thick["load"])
            assert unique.setdefault(key,values) == values
    assert len(unique) == 8
