import json
from pathlib import Path
import pytest
from projects.manipulator import embodiment_section_transfer_dataset as study


def stored():
    return json.loads(study.ARCHIVE.read_bytes())


def test_exact_export_and_split_roles():
    assert study.encoded(study.export()).encode()==study.ARCHIVE.read_bytes()
    for fixture,role in study.ROLES.items():
        rows=study.read_split(study.ARCHIVE,role)
        assert {r["fixture"] for r in rows}=={fixture}
        assert {r["wall_mm"] for r in rows}=={"4.0","4.1"}
    with pytest.raises(ValueError,match="split"):
        study.read_split(study.ARCHIVE,"training")


def test_unique_measurements_and_distinct_failure():
    data=stored()
    rows=data["episodes"]
    assert len({r["episode_id"] for r in rows})==6
    traces=[m["trace_sha256"] for r in rows for m in r["marks"] or []]
    assert len(set(traces))==len(traces)==10
    assert len({p["trace_sha256"] for d in data["designs"].values() for p in d["commissioning"].values()})==4
    by={(r["fixture"],r["wall_mm"]):r for r in rows}
    missing=by["shim_carrier","4.0"]
    assert missing["status"]=="unassessed" and missing["marks"] is missing["outcome"] is missing["source"] is None
    failed=by["manifold","4.0"]
    assert [m["status"] for m in failed["marks"]]==["passed","passed"]
    assert failed["status"]=="failed" and failed["outcome"]["failures"]==["stress_pa"]
    assert sum(r["status"]=="feasible" for r in rows)==4


@pytest.mark.parametrize("edit",["fabricate","leak","duplicate","provenance"])
def test_reader_rejects_tampering(tmp_path,edit):
    data=stored()
    row=next(r for r in data["episodes"] if r["status"]=="unassessed")
    if edit=="fabricate":
        row["marks"]=data["episodes"][0]["marks"]
    elif edit=="leak":
        row["role"]="design_selection"
    elif edit=="duplicate":
        data["episodes"].append(data["episodes"][0])
    else:
        data["sources"][next(iter(data["sources"]))]="0"*64
    path=tmp_path/"altered.json"
    path.write_text(study.encoded(data))
    with pytest.raises(ValueError,match="canonical"):
        study.read_split(path,"design_selection")
