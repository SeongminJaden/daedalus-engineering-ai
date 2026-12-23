import copy
import json
import pytest
from projects.manipulator import embodiment_arch_paired_subset as subset

ROOT = subset.fixed.bc.ROOT
ARCHIVE = ROOT / "embodiment-arch-paired-subset-v1.json"


def test_exact_reproduction_schema_and_evidence_coverage():
    doc = subset.build()
    assert ARCHIVE.read_bytes() == (json.dumps(doc,indent=2,allow_nan=False)+"\n").encode()
    schema = json.loads((ROOT/"embodiment-arch-paired-subset-v1.schema.json").read_bytes())
    assert set(schema["required"]) <= doc.keys()
    assert schema["properties"]["schema"]["const"] == doc["schema"]
    assert [len(doc[k]) for k in ("tasks","routes","designs","poses","rows")] == [2,8,6,330,990]
    assert sum(len(r["route_ids"]) for r in doc["rows"]) == 1056
    assert {r["mode"] for r in doc["routes"].values()} == {"fresh_inference","fixed_first_setpoint"}
    overlap = 0
    for e in doc["rows"]:
        design = doc["designs"][e["design_sha256"]]
        thin = design["wall_mm"] == 2
        original = design["base_height_mm"] == 90
        recorded = doc["poses"][e["pose_id"]]["kind"] == "recorded"
        assert (e["gravity_holding_nm"] is None) == thin
        assert (e["static_forearm"] is None) == original
        assert (e["cad_pairs"] is None) == (thin or (original and not recorded))
        if e["static_forearm"]:
            assert e["static_forearm"]["zero"]["peak_von_mises_pa"] == 0
        overlap += sum(p["status"] == "positive_material_overlap" for p in e["cad_pairs"] or [])
    assert overlap == 62


@pytest.mark.parametrize("fault,reason",[("split","Split"),("duplicate","Duplicate"),("design","mismatched"),
                                          ("altered_measurement","pinned source")])
def test_rejects_invalid_projection(tmp_path,fault,reason):
    doc = json.loads(ARCHIVE.read_bytes())
    if fault == "split":
        next(iter(doc["tasks"].values()))["split"]="train"
    elif fault == "duplicate":
        doc["rows"].append(copy.copy(doc["rows"][0]))
    elif fault == "design":
        doc["rows"][0]["record_id"]=doc["rows"][1]["record_id"]
    else:
        next(e for e in doc["rows"] if e["gravity_holding_nm"])["gravity_holding_nm"][0] = 100.
    path=tmp_path/"tampered.json"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError,match=reason):
        subset.validate(path)
