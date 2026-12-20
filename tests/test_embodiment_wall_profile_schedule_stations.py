import json
import pytest
from projects.manipulator import embodiment_wall_profile_schedule_stations as s


def test_station_and_phase_fixed_for_both_model_assignments(monkeypatch):
    monkeypatch.setattr(s.prior.transfer.bias.prior.pilot,"simulate",lambda n,**kwargs:kwargs)
    for n in s.NAMES:
        kw=s.replay((n,[.4,.7,.9,1.]))
        assert kw["velocity_phase"]==.5 and kw["task_id"]=="panel_rows-02"
        assert kw["wall_mm"]==5.94 and kw.get("indicated_mm",5.94)==(5.94 if n=="matched" else 5.92)
        assert kw.get("torque_matches_physical",False)==(n=="torque_only")
    with pytest.raises(ValueError):
        s.replay(("unknown",[1.]))


def test_measured_half_results_and_all_eight_counts():
    ref=s.prior.transfer.bias.prior.ref
    d=json.loads((ref.ROOT/"embodiment-wall-profile-schedule-stations-v1.json").read_bytes())
    zero=ref.frozen("embodiment-wall-profile-schedule-transfer-v1.json",s.ZERO_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",d["source_sha256"]["limits"])
    assert d["fractions"]=={"profile_B":zero["profile_B_fractions"],"retimed":zero["fractions"]}
    assert len(d["cases"])==2 and d["task_sha256"]==zero["task_sha256"]
    for c in d["cases"]:
        assert c["verified_prefix_and_fit"] and c["velocity_phase"]==.5
        for k in s.LABELS:
            trial=c["trials"][k]
            assert trial["sample_count"]==768
            assert c[k]["passed"]==s.prior.transfer.bias.prior.verdict(trial,control)["all_pass"]
    for k in s.LABELS:
        passed=sum(c[k]["passed"] for c in d["cases"])
        assert d["all_eight_counts"][k]==zero["all_six_pass_counts"][k]+passed
        assert d["station02_counts"][k]==zero["station02_pass_counts"][k]+passed
