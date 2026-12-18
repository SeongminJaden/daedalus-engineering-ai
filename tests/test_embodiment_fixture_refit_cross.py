from copy import deepcopy
import pytest
from projects.manipulator import embodiment_fixture_refit_cross as cross


def test_only_off_diagonal_is_simulated_and_hash_forwarded(monkeypatch):
    frozen=cross.diagonals()
    called=[]
    def fake(key,early_phase,hold_phase,expected_prehold_sha256):
        role,repeat=key
        assert repeat and early_phase!=hold_phase
        row=deepcopy(frozen[role,early_phase])
        assert row["hold_fit"]["raw_history_sha256"]==expected_prehold_sha256
        row["prehold_evidence"]={"raw_history_sha256":expected_prehold_sha256}
        row["passed_sampled_task"]=False
        called.append((role,early_phase,hold_phase))
        return row
    monkeypatch.setattr(cross,"run",fake)
    for r in cross.ROLES:
        for p in cross.PHASES:
            with pytest.raises(ValueError,match="missing"):
                cross.missing((r,p,p))
            assert not cross.missing((r,p,.5-p))["passed_sampled_task"]
    assert len(set(called))==4


def test_changed_transfer_or_prehold_window_is_rejected():
    row=cross.diagonals()["candidate",.5]
    mixed=deepcopy(row)
    mixed["prehold_evidence"]["raw_history_sha256"]="wrong"
    with pytest.raises(ValueError,match="window"):
        cross.compare(row,mixed)
    mixed["at_2s"]["position_base_m"][0]+=.001
    with pytest.raises(ValueError,match="onset"):
        cross.compare(row,mixed)
