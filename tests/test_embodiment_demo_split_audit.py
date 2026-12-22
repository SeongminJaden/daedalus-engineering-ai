import json
import hashlib
from pathlib import Path
import pytest
from projects.manipulator import embodiment_demo_split_audit as model

DATA = Path(__file__).resolve().parents[1]/"docs/physical_ai"
DEMO = DATA/"embodiment-demo-v1.json"
OUTPUTS = [DATA/f"embodiment-{kind}-evaluation-v1.jsonl" for kind in ("demo","policy")]


def copy_demo(tmp_path, split):
    doc = json.loads(DEMO.read_text())
    doc.update(split=split,demo_id="renamed-copy")
    del doc["content_sha256"]
    doc["content_sha256"] = model._digest(doc)
    path = tmp_path/"copy.json"
    path.write_text(json.dumps(doc))
    return path


def test_same_split_duplicates_and_both_archives(tmp_path):
    report = model.audit([DEMO,copy_demo(tmp_path,"held_out")],OUTPUTS)
    assert report["independent_groups"] == report["duplicate_sources"] == 1
    assert [r["rows"] for r in report["checked_outputs"]] == [len(p.read_text().splitlines()) for p in OUTPUTS]
    assert [r["file_sha256"] for r in report["checked_outputs"]] == [hashlib.sha256(p.read_bytes()).hexdigest() for p in OUTPUTS]


def test_relabelled_trajectory_conflicts(tmp_path):
    with pytest.raises(ValueError,match="Conflicting splits"):
        model.audit([DEMO,copy_demo(tmp_path,"development")])


@pytest.mark.parametrize("change", [
    {"trajectory_group_id":"unknown"}, {"split":"development"}, {"sample":True},
    {"source_sha256":"forged"}, {"content_sha256":"forged"}, {"pair_id":"wrong"},
    {"schema":"unsupported"}
])
def test_invalid_lineage(tmp_path,change):
    row=json.loads(OUTPUTS[0].read_text().splitlines()[0])
    path=tmp_path/"rows.jsonl"
    path.write_text(json.dumps(dict(row,**change)))
    with pytest.raises(ValueError,match="rows.jsonl:1"):
        model.audit([DEMO],[path])


@pytest.mark.parametrize("invalid", ["", "{", "[]", '{"schema":"a","schema":"b"}'])
def test_malformed_jsonl(tmp_path,invalid):
    path=tmp_path/"broken.jsonl"
    path.write_text(invalid)
    with pytest.raises(ValueError,match="broken.jsonl"):
        model.audit([DEMO],[path])
