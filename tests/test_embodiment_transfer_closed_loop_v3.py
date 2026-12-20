import json

import pytest

from projects.manipulator import embodiment_transfer_closed_loop_extension as e
from projects.manipulator.embodiment_transfer_closed_loop_v3 import PARENT_SHA


def inputs():
    manifest,protocol=e.runner.cmds.qualification.assets()
    parent=e.runner.fixture.load("embodiment-transfer-closed-loop-v2.json",PARENT_SHA)
    return manifest,protocol,parent


@pytest.mark.parametrize("change",["receipt","source","skip","duplicate","roster","digest"])
def test_parent_inventory_rejects_drift(change):
    m,p,d=inputs()
    if change=="receipt":
        d["development_parity"]["canonical_digest_match"]=None
    elif change=="source":
        d["source_sha256"][e.runner.COMMANDS]="wrong"
    elif change=="skip":
        d["cases"].pop()
    elif change=="duplicate":
        d["cases"].append(d["cases"][0])
    elif change=="digest":
        d["cases"][0]["task_sha256"]="wrong"
    else:
        d["roster"][0]["status"]="pass"
    with pytest.raises(ValueError):
        e.validate(m,p,d,2)


def test_torque_only_model_routing(monkeypatch):
    _,protocol,_=inputs()
    observed={}
    def capture(n,**kwargs):
        observed.update(kwargs)
    monkeypatch.setattr(e.runner.pilot,"simulate",capture)
    e.runner.run(dict(task=dict(task_id="task",task_sha256="task_sha")),protocol,2)
    assert observed["wall_mm"]==5.94 and observed["indicated_mm"]==5.92
    assert observed["torque_matches_physical"] is True
    assert not observed.get("predictor_matches_physical") and not observed.get("estimator_matches_physical")
    assert observed["velocity_phase"]==0
    protocol["evaluation_cells_per_target"][2]["torque_wall_mm"]=5.92
    with pytest.raises(ValueError):
        e.runner.run({},protocol,2)


def test_archive_retains_every_trial():
    m,p,d=inputs()
    r=json.loads((e.runner.fixture.ROOT/"embodiment-transfer-closed-loop-v3.json").read_bytes())
    assert r["development_parity"]==d["development_parity"] and r["parent_sha256"]==PARENT_SHA
    assert r["cases"][:4]==d["cases"] and r["added_cases"]==2
    assert r["assigned_cases"]==len(r["roster"])==24 and r["executed_cases"]==6
    assert sum(x["status"]=="unexecuted" for x in r["roster"])==18
    e.validate(m,p,r,3)
    control=e.runner.fixture.load(e.runner.evidence.CONTROL,p["source_sha256"][e.runner.evidence.CONTROL])
    for t,c in zip(m["tasks"],r["cases"][4:],strict=True):
        assert c["task_sha256"]==t["task_sha256"] and c["condition"]==p["evaluation_cells_per_target"][2]
        trial=c["trial"]
        score=e.runner.evidence.cell(-20,trial,control)
        reasons=score["failure_reasons"]
        if not trial["run"]["fit"] or trial["run"]["fit"]["mass_kg"] is None:
            reasons=[*reasons,"unassessed_payload_estimate"]
        assert reasons==c["failure_reasons"] and c["status"]==("fail" if reasons else "pass")
