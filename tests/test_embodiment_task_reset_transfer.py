import pytest
from projects.manipulator import embodiment_task_reset_transfer as study


def test_seal_before_target_read_no_reselection(monkeypatch):
    events=[]
    read,seal=study.io.read,study.seal
    def observed_read(root,ref):
        events.append(ref[0])
        return read(root,ref)
    def observed_seal(dev,caps):
        events.append("seal")
        return seal(dev,caps)
    monkeypatch.setattr(study.io,"read",observed_read)
    monkeypatch.setattr(study,"seal",observed_seal)
    report=study.audit()
    assert events[:4]==[study.io.DATA[0],"seal","seal","seal"]
    results=report["evaluations"]
    assert results["registered"]["frozen_selection"]=="3.60" and results["registered"]["frozen_status"]=="eligible"
    x=results["stress_torque_reserve"]
    assert x["frozen_selection"]=="3.66" and x["frozen_status"]=="ineligible"
    assert x["scored"]["3.60"]["status"]=="eligible" and x["scored"]["3.66"]["margins"]["requested_nm"]<0
    assert results["incompatible_reserves"]["frozen_status"]=="abstained"
    assert all(v["full_batch_duty"] is None for v in results.values())


def test_reject_trace_leakage_and_preserve_policy_abstention():
    root=study.io.choice.ROOT
    dev=study.development(root)
    new,relay=[study.io.read(root,r) for r in (study.stations.RESET,study.stations.RELAY)]
    dev["rows"]["3.60"]["commission"][0]=new["rows"][0]["phases"]["hold"]["run"]["trace_sha256"]
    with pytest.raises(ValueError,match="across split"):
        study.evaluate(dev,study.seal(dev,study.BASE),new,relay)
    rec=dict(action="abstained",metrics={},passed=None,task_trace=None)
    assert study.verdict(rec,study.BASE)["status"]=="policy_abstained"
    assert study.verdict(dict(rec,action="issued"),study.BASE)["status"]=="unknown"
