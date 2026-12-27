import json
import pytest
from projects.manipulator import embodiment_ak70_tolerance_dataset as dataset


def test_roundtrip_and_unique_counts(tmp_path):
    d=dataset.export()
    p=tmp_path/"records.json"
    p.write_bytes(dataset.fmt.encode(d))
    assert dataset.read_dataset(p)==d==dataset.export()
    assert len(d["commissioning"])==3 and len(d["episodes"])==6 and len(d["decisions"])==4
    assert len({e["output"]["trace_sha256"] for e in d["episodes"]})==6
    for e in d["episodes"]:
        assert d["commissioning"][e["input"]["commissioning_id"]]["release_sha256"]==e["input"]["release_sha256"]


@pytest.mark.parametrize("mutate",["missing","duplicate","split","trace"])
def test_reader_rejects_leakage_missing_and_tamper(tmp_path,mutate):
    d=dataset.export()
    rows=d["episodes"]
    if mutate=="missing": rows.pop()
    elif mutate=="duplicate": rows[-1]=rows[0]
    elif mutate=="split": rows[0]["role"]="train"
    else: rows[0]["output"]["trace_sha256"]="invented"
    p=tmp_path/"invalid.json";p.write_text(json.dumps(d))
    with pytest.raises(ValueError):
        dataset.read_dataset(p)


def test_censored_label_and_invalid_source(tmp_path):
    row=dict(status="withheld_static",trace_sha256=None,metrics=None,failures=["holding"])
    assert dataset.outcome(row)["dynamic_pass"] is None
    with pytest.raises(ValueError):
        dataset.outcome(dict(row,status="passed"))
    (tmp_path/dataset.SOURCE[0]).write_text("{}")
    with pytest.raises(ValueError,match="Changed source"):
        dataset.export(tmp_path)
