from copy import deepcopy
import json

import pytest
from projects.manipulator import embodiment_sealed_drive_dataset as dataset


def test_reconstruct_without_transfer_sources(tmp_path, monkeypatch):
    d=dataset.export()
    p=tmp_path/"data.json"
    p.write_text(json.dumps(d))
    assert dataset.read_dataset(p)==json.loads(p.read_text())
    dev=d["development"]
    original=dataset.fmt.read
    def development_only(root,name,sha):
        assert name in dev["source_hashes"]
        return original(root,name,sha)
    monkeypatch.setattr(dataset.fmt,"read",development_only)
    assert dataset.reconstruct(dev)==d["decisions"]
    assert [c["body"]["choice"] for c in d["decisions"]]==["ak70",None]
    with pytest.raises(ValueError):
        dataset.reconstruct(d["transfer"])
    missing,=[e for e in d["episodes"] if not e["observed"]]
    assert (missing["drive"],missing["task"],missing["passed"],missing["metrics"])==("ak80","drain",None,None)
    assert len({e["trace_sha256"] for e in d["episodes"] if e["observed"]})==3


@pytest.mark.parametrize("tamper",["fabricated","duplicate","leak","hash"])
def test_reject_tamper(tmp_path,tamper):
    d=dataset.export()
    if tamper=="fabricated":
        d["transfer"]["rows"]["ak80"]["dynamic_pass"]=True
    elif tamper=="duplicate":
        d["episodes"].append(deepcopy(d["episodes"][0]))
    elif tamper=="leak":
        d["development"]["inputs"]["rows"]["ak70"]["task"]="drain"
    else:
        d["episodes"][0]["release_sha256"]="other"
    path=tmp_path/"changed.json"
    path.write_text(json.dumps(d))
    with pytest.raises(ValueError,match="lineage"):
        dataset.read_dataset(path)
