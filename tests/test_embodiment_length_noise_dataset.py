from copy import deepcopy
import hashlib
import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_length_noise_dataset as audit

FILE=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-length-noise-evaluation-v1.json"


def dataset():
    return json.loads(FILE.read_bytes())


def test_durable_example_and_pairing():
    assert hashlib.sha256(FILE.read_bytes()).hexdigest()=="8237b7ca89837f5a4b748d73e786ae6a4015377b9006e5665ba5067b3b48ab1f"
    data=dataset()
    audit.validate(data,dataset())
    assert len({r["row_id"] for r in data["rows"]})==8
    assert len({r["goal_id"] for r in data["rows"]})==2
    assert {r["split_group_sha256"] for r in data["rows"]}=={data["task_sha256"]}
    for r in data["rows"]:
        assert r["goal_m"]==data["task"]["goals_m"][r["goal_index"]]
        assert r["outcome"]["summary"]["terminal_error_m"]<=data["clocks_and_limits"]["goal_limit_m"]
        assert r["outcome"]["summary"]["peak_applied_nm"]<=data["clocks_and_limits"]["cap_nm"]


@pytest.mark.parametrize("mutation",["duplicate","missing_source","missing_fit","training","relabel","goal","trace"])
def test_validator_refuses_tampering(mutation):
    expected=dataset()
    changed=deepcopy(expected)
    first=changed["rows"][0]
    if mutation=="duplicate":
        changed["rows"][-1]=first
    elif mutation=="missing_source":
        del changed["sources"]["noise"]
    elif mutation=="missing_fit":
        del first["fit_observations_sha256"]
    elif mutation=="training":
        changed["scope"]["policy_training_on_this_export"]=True
    elif mutation=="relabel":
        changed["task"]["split"]="train"
    elif mutation=="goal":
        first["goal_m"]=[0.]*3
    else:
        first["outcome"]["summary"]["controller_trace_sha256"]="0"*64
    with pytest.raises(ValueError):
        audit.validate(changed,expected)


def test_absent_path_and_stopped_prefix_remain_unassessed():
    assert audit.outcome(dict(run=None,status="abstained"))==dict(status="abstained",summary=None,run_sha256=None)
    r=dict(completed=False,stop={"tick":1},terminal_task_error_m=None,clipped_commands=0,trace=[])
    b=dict(checks={"tracking":None},peaks={"stress_pa":None,"displacement_m":None},samples=[])
    output=audit.outcome(dict(status="unassessed",run=dict(rigid=r,beam=b)))
    assert output["summary"]["stop"]=={"tick":1}
    assert output["summary"]["terminal_error_m"] is None and output["summary"]["peak_stress_pa"] is None


def test_source_hash_before_loading(tmp_path):
    p=tmp_path/"unverified"
    p.write_text("{}")
    with pytest.raises(ValueError,match="source bytes"):
        audit.export(p,p,p,p)
