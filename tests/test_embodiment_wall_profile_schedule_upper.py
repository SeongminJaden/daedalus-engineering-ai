import json
import pytest
from projects.manipulator import embodiment_wall_profile_schedule_upper as s


def test_fixed_endpoint_and_relative_bias(monkeypatch):
    monkeypatch.setattr(s.bias.prior.pilot,"simulate",lambda n,**kw:kw)
    for n,p in s.CELLS:
        kw=s.replay((n,p),fractions=[1.])
        assert kw["velocity_phase"]==p and kw["wall_mm"]==5.98
        assert kw.get("indicated_mm",5.98)==(5.98 if n=="matched" else 5.96)
        assert kw.get("torque_matches_physical",False)==(n=="torque_only")
    with pytest.raises(ValueError):
        s.replay(("torque_only",0.),fractions=[1.])


def test_archive_freezes_profile_checks_mass_and_retains_control_coverage():
    ref=s.bias.prior.ref
    d=json.loads((ref.ROOT/"embodiment-wall-profile-schedule-upper-v1.json").read_bytes())
    coverage=ref.frozen("embodiment-wall-profile-schedule-stations-v1.json",s.STATIONS_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",d["source_sha256"]["limits"])
    assert d["fractions"]==coverage["fractions"]["retimed"] and d["mass_headroom_kg"]>0
    assert len(d["cases"])==2
    for c in d["cases"]:
        t=c["trial"]
        assert t["forearm_mass_kg"]==d["manufactured_mass_kg"] and t["sample_count"]==768
        assert c["retimed_upper"]["passed"]==s.bias.prior.verdict(t,control)["all_pass"]
        if c["assignment"]=="matched":
            pair=c["upper_B_comparison"]
            assert pair["verified_prefix_and_fit"] and pair["source"]=="new_replay"
        else:
            assert c["upper_B_comparison"] is None
    assert d["both_pass"]==all(c["retimed_upper"]["passed"] for c in d["cases"])
