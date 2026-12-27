from copy import deepcopy
import pytest
from projects.manipulator import embodiment_precedence_continuation_transfer as study


def test_transfer_retains_reserve_failure_and_predecessor_stop():
    cases=study.report()["contexts"]
    assert cases["registered"]["continuation"]["status"]=="passed"
    assert cases["stress_reserve"]["continuation"]["status"]=="passed"
    row=cases["joint_reserve"]["continuation"]
    assert row["physical_passed"] and row["status"]=="failed_reserve"
    assert row["margins"]["torque_nm"]==pytest.approx(-.000472375865884)
    assert cases["mandatory_high_first"]["continuation"]["measured"] is None


def test_missing_handoff_and_changed_receipt():
    plans=study.archive.read(study.archive.ROOT,study.PREFIX)["plans"]
    receipt=study.seal(plans,study.search.ORDERS,91500.,3.58)
    doc=study.archive.read(study.archive.ROOT,study.NEXT)
    doc["rows"]=[]; doc["protocol"]["predecessor_traces"]=[]
    doc["protocol_sha256"]=study.archive.digest(doc["protocol"])
    assert study.transfer(receipt,doc)["status"]=="unobserved_handoff"
    altered=deepcopy(receipt)
    altered["body"]["plan"]["wall_mm"]="3.59"
    with pytest.raises(ValueError,match="Altered"):
        study.transfer(altered,doc)
