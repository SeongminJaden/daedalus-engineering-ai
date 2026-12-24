from copy import deepcopy
import hashlib
import json
import pytest
from projects.manipulator import embodiment_length_noise_v2 as v2


def inputs():
    return v2.read(v2.v1.FILE,v2.v1.SHA),v2.read(v2.FILE,v2.SUPPLEMENT_SHA)


def test_packaged_numeric_decision_reproduces():
    doc,supp=inputs()
    out=v2.decision(doc,supp)
    assert out["feasible"]==["clean_control","signed_noise"]
    assert [sum(r["status"]=="pass" for r in c["records"]) for c in out["choices"]]==[1,4,8]
    assert len({c["run_sha256"] for c in supp["controls"]})==8
    expected=(json.dumps(out,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(expected).hexdigest()=="83b3a89c87eec452cae7f37eb00d120055b47f229458ce24c5788a6613e0db07"


@pytest.mark.parametrize("key",["run_sha256","goal_id","actual_plant_sha256","request_sha256","status"])
def test_refuse_wrong_control(key):
    doc,supp=inputs()
    supp["controls"][0][key]="unrelated"
    with pytest.raises(ValueError,match="mismatch"):
        v2.decision(doc,supp)


def test_missing_metric_or_control_prevents_clean_pass():
    doc,supp=inputs()
    partial=deepcopy(supp)
    partial["controls"][0]["metrics"]["peak_stress_pa"]=None
    assert v2.decision(doc,partial)["choices"][1]["status"]=="unassessed"
    supp["controls"].pop(0)
    assert v2.decision(doc,supp)["feasible"]==["signed_noise"]


def test_run_digest_and_saved_sample_peak_verified():
    run={"rigid":{"terminal_task_error_m":.001,"trace":[{"command":{"applied_nm":[-2.,1.]}}]},
         "beam":{"status":"pass","samples":[{"stress_pa":10.,"displacement_m":1e-7}],
                 "peaks":{"stress_pa":{"stress_pa":10.},"displacement_m":{"displacement_m":1e-7}}}}
    control=dict(status="pass",terminal_error_m=.001,run_sha256=v2.digest(run))
    assert v2.peaks(run,control)["peak_applied_nm"]==2.
    run["beam"]["samples"][0]["stress_pa"]=11.
    with pytest.raises(ValueError,match="digest"):
        v2.peaks(run,control)
    control["run_sha256"]=v2.digest(run)
    with pytest.raises(ValueError,match="witness"):
        v2.peaks(run,control)


def test_file_bytes_rejected(tmp_path):
    p=tmp_path/"supplement"
    p.write_text("{}")
    with pytest.raises(ValueError,match="digest"):
        v2.read(p,v2.SUPPLEMENT_SHA)


def test_conflicting_archived_verdict_refused():
    doc,supp=inputs()
    supp["controls"][0]["metrics"]["peak_stress_pa"]=100001.
    with pytest.raises(ValueError,match="contradicts"):
        v2.decision(doc,supp)
