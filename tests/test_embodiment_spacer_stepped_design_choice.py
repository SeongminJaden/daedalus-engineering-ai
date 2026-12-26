import copy
import json
import pytest
from projects.manipulator import embodiment_spacer_stepped_design_choice as study


def test_byte_reproduction_and_tamper(monkeypatch,tmp_path):
    result=json.dumps(study.audit(),sort_keys=True,separators=(",", ":"),allow_nan=False)
    assert (result+"\n").encode()==study.ARCHIVE.read_bytes()
    monkeypatch.setattr(study,"DIRECTORY",tmp_path)
    (tmp_path/"embodiment-spacer-grid-protocol-v1.json").write_text("{}")
    with pytest.raises(ValueError,match="digest mismatch"):
        study.load("spacer-grid-protocol")


def test_direct_selection_and_boundary():
    d=json.loads(study.ARCHIVE.read_bytes())
    for scenario in d["scenarios"].values():
        caps=scenario["caps"]
        eligible=[]
        for wall,candidate in d["candidates"].items():
            values=[candidate["rows"][k]["metrics"] for k in study.REQUIRED]
            if (candidate["mass_kg"]<=caps["mass_kg"] and
                all(row[k]<=caps[k] for row in values for k in study.METRICS)):
                eligible.append(wall)
        assert scenario["choice"]==min(eligible,key=lambda w:d["candidates"][w]["mass_kg"],default=None)
    caps=dict(study.prior.REGISTERED,stress_pa=d["candidates"]["4.0"]["rows"]["stepped/1"]["metrics"]["stress_pa"])
    assert study.choose(d["candidates"],caps)["choice"]=="4.0"


def test_missing_and_failed_cases():
    d=json.loads(study.ARCHIVE.read_bytes())
    candidates=copy.deepcopy(d["candidates"])
    del candidates["3.9"]["rows"]["spacer/1"]["metrics"]["requested_nm"]
    candidates["4.0"]["rows"]["stepped/2"]["status"]="failed"
    decision=study.choose(candidates,study.prior.REGISTERED)
    assert decision["choice"] is None
    assert [decision["scores"][w]["status"] for w in ("3.9","4.0")]==["unknown","failed"]
    assert d["broader_coverage_control"]["choice"] is None
    assert all(v["missing"]==["saddle/0/excluded","saddle/1/blocked"]
               for v in d["broader_coverage_control"]["scores"].values())
    assert len(d["unexecuted_spacer_pairs"])==55
    assert all(c["physical"] is None for c in d["unexecuted_spacer_pairs"])
