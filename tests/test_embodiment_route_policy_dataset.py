import json

import pytest
from projects.manipulator import embodiment_route_policy_dataset as data


def test_round_trip_and_censored_suffix(tmp_path):
    out = data.export()
    path = tmp_path/"paired.json"
    path.write_text(json.dumps(out))
    assert data.read_dataset(path)==out
    assert len(out["groups"])==1 and len(out["executions"])==2
    assert len({r["episode_id"] for r in out["design_inputs"]})==4
    radial,reg,*nominal = out["route_outcomes"]
    a,b = (out["executions"][m["execution_id"]] for m in radial["marks"])
    assert a["end_sha256"]==b["start_sha256"]
    assert radial["route_eligible"] and not reg["route_eligible"]
    assert reg["marks"][0]["endpoint"]["checks"]["position"] is False
    assert reg["marks"][1]["status"]=="blocked_predecessor" and reg["marks"][1]["execution_id"] is None
    assert all(m["dynamic_pass"] is None for r in nominal for m in r["marks"])
    with pytest.raises(ValueError,match="development"):
        data.read_dataset(path,role="held_out")


@pytest.mark.parametrize("tamper",["split","fabricated_success","duplicate"])
def test_reader_rejects_relabeling(tmp_path,tamper):
    out = data.export()
    if tamper=="split":
        out["groups"][0]["role"]="held_out"
    elif tamper=="fabricated_success":
        out["route_outcomes"][1]["marks"][1]["dynamic_pass"]=True
    else:
        out["route_outcomes"].append(out["route_outcomes"][0])
    path = tmp_path/"changed.json"
    path.write_text(json.dumps(out))
    with pytest.raises(ValueError,match="authenticated"):
        data.read_dataset(path)
