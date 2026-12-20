import json
import pytest
from projects.manipulator import embodiment_wall_profile_schedule_transfer as s


def test_only_frozen_assignments_replayed(monkeypatch):
    monkeypatch.setattr(s.transfer.station,"replay",lambda v:("matched",v))
    monkeypatch.setattr(s.transfer,"replay",lambda v:("torque_only",v))
    for name in ("matched","torque_only"):
        assert s.replay(name,fractions=[1.])==(name,[1.])
    with pytest.raises(ValueError):
        s.replay("estimator_only",fractions=[1.])


def test_archive_transfer_joins_identical_fraction_and_task():
    ref=s.transfer.bias.prior.ref
    d=json.loads((ref.ROOT/"embodiment-wall-profile-schedule-transfer-v1.json").read_bytes())
    design=ref.frozen("embodiment-wall-profile-schedule-matrix-v1.json",s.MATRIX_SHA)
    old=ref.frozen("embodiment-wall-profile-assignment-transfer-v1.json",s.matrix.phase.TRANSFER_SHA)
    b,=(c for c in old["cases"] if c["fractions"]==d["profile_B_fractions"])
    assert d["fractions"]==design["fractions"] and d["task_sha256"]==old["task_sha256"] and d["velocity_phase"]==0.
    assert d["split"]=="development" and {r["assignment"] for r in d["cases"]}=={"matched","torque_only"}
    for row in d["cases"]:
        base=b["station02"][row["assignment"]]
        assert row["profile_B"]=={k:v for k,v in base.items() if k!="fit_mass_kg"}
        assert row["verified_prefix_and_fit"] and row["trial"]["sample_count"]==768
    for key in ("profile_B","retimed"):
        count=sum(row[key]["passed"] for row in d["cases"])
        assert d["station02_pass_counts"][key]==count
        assert d["all_six_pass_counts"][key]==count+design["pass_counts"][key]
