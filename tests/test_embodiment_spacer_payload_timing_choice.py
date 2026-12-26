import copy
import json
import pytest
from projects.manipulator import embodiment_spacer_payload_timing_choice as study


def test_reproduce_and_refuse_changed_release():
    text=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert text.encode()==study.ARCHIVE.read_bytes()
    base,slow,mass=(study.load(k) for k in (study.HIGH,study.SLOW,study.MASS))
    slow["outcomes"]["3.9"]["release_sha256"]="bad"
    with pytest.raises(ValueError, match="Release mismatch"):
        study.bind(base,slow,mass)


def test_decision_and_independent_budget_check():
    d=json.loads(study.ARCHIVE.read_bytes())
    for context in d["contexts"].values():
        caps=context["caps"]
        valid=[]
        for key,opt in d["options"].items():
            rows=list(opt["phases"].values())
            assert all(row["status"]=="passed" for row in rows)
            total=sum(row["metrics"]["observed_s"] for row in rows)
            if (total<=caps["deadline_s"] and
                all(row["metrics"][k]<=caps[k] for row in rows for k in ("stress_pa","requested_nm"))):
                valid.append((opt["mass_kg"],total,key))
        assert context["choice"]==(min(valid)[2] if valid else None)
    assert d["contexts"]["stress_reserve/3.50s"]["choice"]=="4.0/16"
    assert d["contexts"]["stress_reserve/3.75s"]["choice"]=="3.9/20"
    assert d["contexts"]["torque_reserve/3.75s"]["status"]=="no_feasible_option"


def test_unknown_distinguished_from_failure_and_control_prefix_count():
    d=json.loads(study.ARCHIVE.read_bytes())
    unknown=copy.deepcopy(d["options"])
    del unknown["4.0/16"]["phases"]["hold"]
    r=study.decide(unknown,d["contexts"]["stress_reserve/3.50s"]["caps"])
    assert r["choice"] is None and r["status"]=="unknown" and r["unknown"]==["4.0/16"]
    for w in ("3.9","4.0"):
        for name in ("movement","hold"):
            assert d["options"][w+"/16"]["phases"][name]==d["options"][w+"/20"]["phases"][name]
