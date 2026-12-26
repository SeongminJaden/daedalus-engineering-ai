import hashlib

import pytest
from projects.manipulator import embodiment_paired_drive_holdout as study


def test_transfer_censoring_and_regeneration():
    report=study.audit()
    assert report["observed_executions"]==8
    assert set(report["evaluation_groups"].values()).isdisjoint(report["seal"]["body"]["groups"].values())
    scenarios=report["scenarios"]
    assert scenarios["registered"]["observed_mass_regret_kg"]==0
    torque=scenarios["lower_torque"]
    assert torque["status"]=="ineligible" and torque["observed_oracle"] is None
    legs=torque["candidates"][torque["frozen_choice"]]["families"]
    assert legs["bayonet_socket"]["status"]=="eligible" and legs["locking_collar"]["status"]=="ineligible"
    assert all(v["status"]=="unassessed" for k,v in torque["candidates"].items() if k.endswith("/frozen"))
    assert hashlib.sha256(study.io.prior.encoded(report).encode()).hexdigest()==(
        "23c5ae2b51d9aff3c13bab89174f0acaf3c25bbaeba03629f8fe78c8c362c8b7")


def test_reject_duplicate_group_and_mismatched_handoff():
    def read(ref):
        return study.io.pinned(study.io.ROOT/ref[0],ref[1])
    seal=study.seal(read(study.DEV))
    archive=read(study.TEST["locking_collar"])
    with pytest.raises(ValueError,match="Duplicate"):
        study.prepare(seal,archive,{archive["task"]["task_sha256"]},set())
    case=next(iter(archive["task"]["cases"].values()))
    case["modes"]["adapted"]["legs"][1]["start"]["qd_rad_s"][0]+=.01
    with pytest.raises(ValueError,match="handoff"):
        study.prepare(seal,archive,set(),set())


def test_reject_evaluation_family_in_selection():
    d=study.io.pinned(study.io.ROOT/study.DEV[0],study.DEV[1])
    d["task_sha256"]["bayonet_socket"]="spliced"
    with pytest.raises(ValueError,match="split"):
        study.seal(d)
