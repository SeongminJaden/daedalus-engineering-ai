from copy import deepcopy
import hashlib
import pytest
from projects.manipulator import embodiment_equivariant_wall_dataset as study


def test_portable_consumer_regenerates_selection_without_source_reads(tmp_path,monkeypatch):
    data=study.export()
    raw=study.prior.encoded(data).encode()
    assert hashlib.sha256(raw).hexdigest()==study.EXPORT_SHA
    file=tmp_path/"paired.json"
    file.write_bytes(raw)
    monkeypatch.setattr(study,"ROOT",tmp_path/"no-archives")
    reconstructed=study.consume(file)
    assert reconstructed["choice"]==data["recorded_output"]["choice"]=="4.1"
    assert reconstructed["scores"]["4.0"]["failed"]==["stress_pa"]
    assert reconstructed["scores"]["4.1"]["metrics"]["stress_pa"]==pytest.approx(94740.80508071157)
    assert {w:s["status"] for w,s in reconstructed["scores"].items()}==data["recorded_output"]["statuses"]


def test_roles_and_missing_transfer():
    data=study.export()
    packet=data["selection_inputs"]
    assert packet["role"]=="design_selection" and packet["original_role"]=="retrospective_transfer"
    assert "transfer" not in packet
    e=data["transfer"]
    assert e["role"]=="evaluation_only_reused_fixture" and e["cases"]["4.0"] is None
    legs=e["cases"]["4.1"]["legs"]
    assert [l["status"] for l in legs]==["passed","excluded"]
    assert legs[1]["trace_sha256"] is None and e["chosen_status"]=="unknown"
    assert len({m["trace_sha256"] for d in packet["designs"].values() for m in d["marks"]})==4
    for c in data["spacer_controls"]["cases"].values():
        assert c["status"]=="abstained" and c["score"] is None


def test_forged_lineage_or_fabricated_outcome_rejected(tmp_path):
    data=study.export()
    forged=deepcopy(data["selection_inputs"])
    forged["designs"]["4.1"]["marks"][0]["trace_sha256"]="0"*64
    with pytest.raises(ValueError,match="Untrusted"):
        study.choose(forged)
    with pytest.raises(ValueError,match="Untrusted"):
        study.choose(data["transfer"])
    data["transfer"]["cases"]["4.0"]=data["transfer"]["cases"]["4.1"]
    path=tmp_path/"forged.json"
    path.write_text(study.prior.encoded(data))
    with pytest.raises(ValueError,match="digest"):
        study.consume(path)
