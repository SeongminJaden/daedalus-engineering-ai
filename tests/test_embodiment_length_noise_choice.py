from copy import deepcopy
import hashlib
import json

import pytest
from projects.manipulator import embodiment_length_noise_choice as audit


def source():
    return json.loads(audit.FILE.read_bytes())


def test_packaged_decision_and_unique_coverage():
    p=audit.study()
    raw=(json.dumps(p,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="5e0a7c24d8614e89ad9c7782a85d592eef10e55f0b26ad0603e1ac60a91cbfc7"
    assert p["registered_feasible"]==["clean_control","signed_noise"]
    assert p["numeric_feasible"]==["signed_noise"]
    assert [c["observed_count"] for c in p["choices"]]==[4,4,8]
    for c in p["choices"]:
        assert len({r["run_sha256"] for r in c["records"]})==c["required_count"]
    assert all(r["metrics"]["peak_stress_pa"] is None for r in p["choices"][1]["records"])


def test_missing_scenario_and_abstention_do_not_count_as_pass():
    d=source()
    d["rows"].pop()
    p=audit.decide(d)
    assert p["choices"][2]["registered_status"]=="unassessed" and p["choices"][2]["observed_count"]==7
    assert p["choices"][1]["observed_count"]==4
    d=source()
    d["rows"][0]["outcome"]=dict(status="abstained",summary=None,run_sha256=None)
    assert "signed_noise" not in audit.decide(d)["registered_feasible"]


def test_threshold_equality_and_independent_failure():
    assert audit.score(audit.LIMITS)=="pass"
    d=source()
    outcome=d["rows"][0]["outcome"]
    outcome["summary"]["peak_stress_pa"]=100001.
    with pytest.raises(ValueError,match="contradicts"):
        audit.decide(d)
    outcome["status"]="fail"
    assert audit.decide(d)["choices"][2]["numeric_status"]=="fail"
    d["clocks_and_limits"]["goal_limit_m"]=.002
    with pytest.raises(ValueError,match="registered"):
        audit.decide(d)


@pytest.mark.parametrize("field",["pointer","run_sha256","terminal_error_m","status"])
def test_disagreeing_duplicates_are_refused(field):
    d=source()
    d["rows"][0]["clean_control"][field]=None
    with pytest.raises(ValueError,match="duplicate control"):
        audit.decide(d)


def test_duplicate_key_or_wrong_split_rejected():
    d=source()
    d["rows"].append(deepcopy(d["rows"][0]))
    with pytest.raises(ValueError,match="duplicate scenario"):
        audit.decide(d)
    d=source()
    d["rows"][0]["split_group_sha256"]="incorrect"
    with pytest.raises(ValueError,match="split"):
        audit.decide(d)
