from collections import Counter
from hashlib import sha256
from itertools import product
import json
import pytest

from projects.manipulator import embodiment_wall_profile_evidence as s


def test_all_coordinates_source_digests_and_unknowns():
    d=s.study()
    assert d==json.loads((s.ref.ROOT/"embodiment-wall-profile-evidence-v1.json").read_bytes())
    assert d["counts"]=={"pass":12,"fail":0,"unknown":12}
    assert len(d["records"])==24
    for key in product(s.STATIONS,s.WALLS,s.ASSIGNMENTS,s.PHASES):
        r=s.query(d,*key)
        assert tuple(r[k] for k in s.KEYS)==key
        station,wall,assignment,phase=key
        observed=wall==5.94 or (station==s.STATIONS[0] and (assignment,phase) in (("matched",0.),("torque_only",.5)))
        assert (r["status"]=="pass")==observed
        if observed:
            file=r["source_file"]
            assert sha256((s.ref.ROOT/file).read_bytes()).hexdigest()==r["source_sha256"]==d["sources"][file]
            assert all(r["metrics"][k] is not None for k in ("transfer_rms_m","effective_margin_nm_rad","peak_displacement_m","forearm_mass_kg"))
        else:
            assert r["status"]=="unknown" and r["metrics"] is None and r["failure_reasons"] is None
    with pytest.raises(ValueError):
        s.query(d,"panel_rows-01",5.95,"matched",0.)


def test_selection_roles_are_not_assigned_to_later_replays():
    d=s.study()
    roles=Counter(r["evidence_role"] for r in d["records"])
    assert roles=={"selection_replay":2,"station01_followup":2,"station_transfer":4,"wall_transfer":4,"unsampled":12}
    for assignment,phase in (("matched",0.),("torque_only",.5)):
        r=s.query(d,"panel_rows-01",5.94,assignment,phase)
        assert r["evidence_role"]=="selection_replay" and r["source_file"]=="embodiment-wall-profile-schedule-v1.json"


def test_incomplete_and_duplicate_trials_do_not_become_passes(monkeypatch):
    original=s.source_trials
    def interrupted(tag,data):
        rows=original(tag,data)
        if tag=="schedule":
            rows[0][1]["sample_count"]=7
        return rows
    monkeypatch.setattr(s,"source_trials",interrupted)
    d=s.study()
    assert d["counts"]["fail"]==1
    failed,=(r for r in d["records"] if r["status"]=="fail")
    assert "incomplete_replay" in failed["failure_reasons"]
    monkeypatch.setattr(s,"source_trials",lambda tag,data:original(tag,data)*2)
    with pytest.raises(ValueError,match="Duplicate"):
        s.study()
