import json

import pytest

from projects.manipulator import embodiment_wall_profile_transfer_protocol as p


def inputs():
    load = p.single.grid.ref.frozen
    return (load(p.MANIFEST, p.extra.station.transfer.MANIFEST_SHA256), p.single.checkpoint(),
            load(p.HISTORY, p.HISTORY_SHA))


def test_frozen_artifact_and_zero_execution():
    record = p.study()
    archive = p.single.grid.ref.ROOT / "embodiment-wall-profile-transfer-protocol-v1.json"
    assert record == json.loads(archive.read_bytes())
    assert record["protocol_sha256"] == p.digest({k:v for k,v in record.items() if k != "protocol_sha256"})
    assert record["transfer_execution"]["executed_cases"] == 0
    assert record["task_audit"]["eligible_unused_targets"] == []
    rows = record["task_audit"]["tasks"]
    assert [r["prior_reserved_assignments"] for r in rows] == [0,0,4,4]
    assert record["embodiment"]["nominal_wall_mm"] == 5.96
    assert record["embodiment"]["tolerance_mm"] == .02
    assert len(record["evaluation_cells_per_target"]) == 12
    for c in record["evaluation_cells_per_target"]:
        offset = .02 if c["assignment"] == "torque_only" else 0
        assert c["predictor_and_estimator_wall_mm"] == round(c["physical_wall_mm"] - offset, 2)
        assert c["torque_wall_mm"] == c["physical_wall_mm"]
    assert record["limits"] == p.single.checkpoint()["limits"]


def test_missing_history_and_used_lineage_cannot_establish_freshness():
    m, e, h = inputs()
    h["cases"] = h["cases"][:4]
    h["assigned"] = len(h["cases"])
    rows = p.audit(m,e,h)["tasks"]
    assert rows[-1]["disposition"] == "previously_used_lineage"
    h.update(cases=[], assigned=0)
    audit = p.audit(m,e,h)
    assert audit["tasks"][-1]["disposition"] == "prior_use_unknown"
    assert not audit["eligible_unused_targets"]


@pytest.mark.parametrize("issue", ["digest", "duplicate_assignment", "mixed_split", "missing_rows"])
def test_invalid_history(issue):
    m,e,h = inputs()
    if issue == "digest":
        h["cases"][0]["task_sha256"] = "wrong"
    elif issue == "duplicate_assignment":
        h["cases"][-1] = h["cases"][0]
    elif issue == "mixed_split":
        e["records"][0]["station"] = "staggered_slots-01"
    else:
        h["cases"].pop()
    with pytest.raises(ValueError):
        p.audit(m,e,h)
