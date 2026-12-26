import copy
import pytest
from projects.manipulator import embodiment_connector_dual_source as study


def test_selected_before_payload_transfer_and_shared_runs_counted_once(monkeypatch):
    events=[]
    reader=study.io.read
    selector=study.seal
    def read(root,ref):
        events.append(ref[0])
        return reader(root,ref)
    def seal(dev,n):
        events.append(n)
        return selector(dev,n)
    monkeypatch.setattr(study.io,"read",read)
    monkeypatch.setattr(study,"seal",seal)
    zero,one=study.audit()["cases"]
    assert events==[study.DEV[0],0,1,study.TRANSFER[0]]
    assert zero["selection"]["body"]["selected"] is None and zero["transfer"]["drives"] is None
    p=one["selection"]["body"]
    assert p["selected"]=="supervisor" and one["transfer"]["status"]=="both_passed"
    for d in study.DRIVES:
        assert [sum(w["status"]=="passed" for w in p["modes"][m][d]["sites"].values()) for m in study.MODES]==[1,2,3]
        assert len({p["modes"][m][d]["sites"]["center_mark"]["trace_sha256"] for m in study.MODES})==1
        assert one["transfer"]["drives"][d]["fallback_sites"]==1
        assert one["transfer"]["drives"][d]["sites"]["outer_tab"]["branch"]=="deterministic_teacher_fallback"


def test_other_drive_release_and_resealed_input_mutation():
    dev=study.io.read(study.io.choice.ROOT,study.DEV)
    payload=study.io.read(study.io.choice.ROOT,study.TRANSFER)
    receipt=study.seal(dev,1)
    changed=copy.deepcopy(receipt)
    changed["body"]["selected"]="octant"
    with pytest.raises(ValueError,match="decision or transfer"):
        study.score(changed,payload)
    a,b=study.DRIVES
    payload["cases"][a]["release"]=payload["cases"][b]["release"]
    with pytest.raises(ValueError,match="release"):
        study.score(receipt,payload)
