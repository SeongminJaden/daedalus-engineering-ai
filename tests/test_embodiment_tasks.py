import json
import shutil

import pytest

from projects.manipulator import embodiment_tasks as tasks


def test_dev_runner_has_no_reserved_evaluations(monkeypatch):
    ledger=tasks.audit()
    assert len({r["trajectory_group_id"] for r in ledger["tasks"]})==4
    evaluated=[]
    def mock(policy,source):
        doc,_=tasks.load_demo(source)
        evaluated.append(doc["demo_id"])
        yield dict(motion=dict(split=doc["split"],demo_sha256=doc["content_sha256"]))
    monkeypatch.setattr(tasks,"wall_rows",mock)
    assert len(list(tasks.development_rows()))==2
    assert evaluated==[r["demo_id"] for r in ledger["tasks"] if r["split"]=="development"]


@pytest.mark.parametrize("fault",["lineage","duplicate","pin","relabel","exploratory"])
def test_corrupt_partitions_rejected(tmp_path,fault):
    folder=tmp_path/"tasks"
    shutil.copytree(tasks.MANIFEST.parent,folder)
    path=folder/"manifest.json"
    spec=json.loads(path.read_bytes())
    a,b=spec["tasks"][0],spec["tasks"][-1]
    if fault=="lineage":
        b["lineage"]=a["lineage"]
    elif fault=="pin":
        a["content_sha256"]="0"*64
    elif fault=="relabel":
        b["split"]="development"
    else:
        src=folder/(a["demo_id"]+".json") if fault=="duplicate" else tasks.ROOT/"embodiment-return-v1.json"
        dst=folder/(b["demo_id"]+".json")
        doc=json.loads(dst.read_bytes())
        doc["samples"]=json.loads(src.read_bytes())["samples"]
        doc.pop("content_sha256")
        doc["content_sha256"]=tasks._digest(doc)
        b["content_sha256"]=doc["content_sha256"]
        dst.write_text(json.dumps(doc))
    path.write_text(json.dumps(spec))
    with pytest.raises(ValueError):
        tasks.audit(path)
