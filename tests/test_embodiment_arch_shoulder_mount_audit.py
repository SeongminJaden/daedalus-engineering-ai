import json
from collections import Counter

import pytest
from projects.manipulator import embodiment_arch_shoulder_mount_audit as model


def test_exact_archived_designs_and_missing_mount_fields():
    doc = model.study()
    archive = model.prior.fixed.bc.ROOT / "embodiment-arch-shoulder-mount-audit-v1.json"
    assert archive.read_bytes() == (json.dumps(doc, indent=2, allow_nan=False)+"\n").encode()
    assert Counter(c["height_mm"] for c in doc["cases"].values()) == {90:2,130:2,171.5625:2}
    for case in doc["cases"].values():
        assert case["joint"]["origin"][1][3] == .15
        assert case["joint"]["name"] == "j2_shoulder" and case["joint"]["parent"] == "base_column"
        assert case["shoulder_to_stock_mm"] == pytest.approx(150-case["height_mm"]/2)
        assert case["mount_inputs"] == dict.fromkeys(model.INPUT_GROUPS)


def test_conflicting_contract_or_frame_requires_review(monkeypatch):
    load = model.prior.fixed.load
    def altered(name, digest):
        doc = load(name, digest)
        if name == model.CONTRACT[0]:
            next(iter(doc["endpoints"].values()))["joint"] = "j2_shoulder"
        return doc
    monkeypatch.setattr(model.prior.fixed, "load", altered)
    with pytest.raises(ValueError, match="contract"):
        model.study()
