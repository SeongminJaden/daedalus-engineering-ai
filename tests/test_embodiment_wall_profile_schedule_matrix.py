from copy import deepcopy
import json

import pytest

from projects.manipulator import embodiment_wall_profile_schedule_matrix as s


def test_fresh_conditions_and_unchanged_fractions(monkeypatch):
    monkeypatch.setattr(s.phase.bias.prior.pilot,"simulate",lambda n,**kwargs:kwargs)
    v=[.4,.67,.92,1.]
    for n,p in s.FRESH:
        kw=s.replay((n,p),fractions=v)
        assert kw["adoption_fractions"]==v and kw["velocity_phase"]==p and kw["wall_mm"]==5.94
        assert kw.get("indicated_mm",5.94)==(5.94 if n=="matched" else 5.92)
    with pytest.raises(ValueError):
        s.replay(("matched",0.),fractions=v)


def test_missing_history_and_changed_fit():
    ref=s.phase.bias.prior.ref
    d=ref.frozen("embodiment-wall-profile-schedule-v1.json",s.SCHEDULE_SHA)
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",d["source_sha256"]["limits"])
    old=d["cases"][0]["trial"]
    trial=deepcopy(old)
    trial["run"]["fit"]["mass_kg"]+=.01
    with pytest.raises(ValueError,match="history or fit"):
        s.compare("torque_only",.5,old,trial,control)
    trial.update(prefix_count=35,sample_count=35,joint_pass=False)
    trial["rigid"]["completed"]=False
    result=s.compare("torque_only",.5,old,trial,control)
    assert not result["verified_prefix_and_fit"] and result["retimed"]["failure_reasons"]==["incomplete_replay"]


def test_archived_schedule_and_all_four_cells():
    ref=s.phase.bias.prior.ref
    old=ref.frozen("embodiment-wall-profile-schedule-v1.json",s.SCHEDULE_SHA)
    d=json.loads((ref.ROOT/"embodiment-wall-profile-schedule-matrix-v1.json").read_bytes())
    assert d["fractions"]==old["selected"]["fractions"] and len(d["new_trials"])==2
    assert {(r["assignment"],r["velocity_phase"]) for r in d["cases"]}=={(n,p) for n in s.phase.NAMES for p in (0.,.5)}
    for r in d["cases"]:
        assert r["verified_prefix_and_fit"]
        assert (r["source"]=="new_replay")==((r["assignment"],r["velocity_phase"]) in s.FRESH)
    for k in ("profile_B","retimed"):
        assert d["pass_counts"][k]==sum(c[k]["passed"] for c in d["cases"])
