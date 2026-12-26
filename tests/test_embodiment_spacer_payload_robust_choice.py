import copy
import json
import pytest
from projects.manipulator import embodiment_spacer_payload_robust_choice as study


def test_byte_reproduction_and_pinned_inputs(tmp_path,monkeypatch):
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    monkeypatch.setattr(study.fixture,"DIRECTORY",tmp_path)
    (tmp_path/"embodiment-spacer-disjoint-pair-v1.json").write_text("{}")
    with pytest.raises(ValueError,match="digest"):
        study.load("spacer-disjoint-pair")


def test_reserves_and_missing_load():
    d=json.loads(study.ARCHIVE.read_bytes())
    assert [(v["baseline_150g"]["choice"],v["robust"]["choice"]) for v in
            (d["contexts"][k] for k in ("registered","stress_reserve","torque_reserve"))]==[("3.9","3.9"),("3.9","4.0"),("3.9",None)]
    empty=d["unobserved_load_control"]
    assert empty["choice"] is None
    for score in empty["scores"].values():
        assert score["status"]=="unknown" and len(score["missing"])==4 and score["elapsed_s"]["250"] is None
    for wall in d["designs"]:
        peak=max(p["metrics"]["requested_nm"] for phases in d["designs"][wall]["loads"].values() for p in phases.values())
        assert d["contexts"]["registered"]["robust"]["scores"][wall]["observed_peaks"]["requested_nm"]==peak


def test_commissioning_and_clock_cannot_be_skipped():
    designs=copy.deepcopy(json.loads(study.ARCHIVE.read_bytes())["designs"])
    del designs["4.0"]["loads"]["200"]["hold"]
    designs["3.9"]["loads"]["200"]["movement"]["status"]="failed"
    result=study.select(designs,[150,200],study.REGISTERED)
    assert result["choice"] is None
    assert result["scores"]["4.0"]["status"]=="unknown" and result["scores"]["3.9"]["status"]=="failed"
    assert study.select(designs,[150],dict(study.REGISTERED,deadline_s=3.49))["choice"] is None
