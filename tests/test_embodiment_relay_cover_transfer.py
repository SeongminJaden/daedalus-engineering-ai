import itertools
import json
import math
import hashlib
from pathlib import Path
import pytest


def test_sealed_lexicographic_fixture_and_own_releases():
    from projects.manipulator import embodiment_relay_cover_transfer as study
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-relay-cover-transfer-v1.json"
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=="5b31c69a97201137b2cde39456426c340f5d4ba6144a9a6f2e67e2d6e9d91ae4"
    report=json.loads(raw)
    p=report["registration"]["body"]
    assert study.io.digest(p)==report["registration"]["sha256"]
    assert [r["goal_m"] for r in p["candidates"]]==[list(g) for g in itertools.product((.434,.458),(.125,.149),(.038,.062))]
    chosen=next((r for r in p["candidates"] if r["eligible"]),None)
    assert p["selected_goal_m"]==(chosen and chosen["goal_m"])
    for c in p["candidates"]:
        assert c["spacing"]["historical_gap_m"]==math.dist(c["goal_m"],c["spacing"]["nearest_historical_m"])
    reset=study.io.pinned(study.RESET)
    for row,src in zip(report["rows"],reset["rows"],strict=True):
        assert row["start"]["release_sha256"]==src["release_sha256"] and row["start"]["identity"]==src["identity"]
        if row["run"] is not None:
            run=row["run"]
            assert run["trace_sha256"]==study.io.digest(run["trace"])
            assert all(run["trace"][0][k]==v for k,v in src["release"].items())
            assert run["trace"][-1]["error_m"]==row["assessment"]["metrics"]["tracking_m"]
        else:
            assert row["assessment"]["metrics"] is None
    passing=[r["start"]["identity"] for r in report["rows"] if r["assessment"]["passed"] is True]
    assert report["selected_design"]==(min(passing,key=lambda i:i["mass_kg"]) if passing else None)


def test_substituted_commissioning_state_is_rejected(monkeypatch):
    from projects.manipulator import embodiment_relay_cover_transfer as study
    verify=study.cap.verify_release
    monkeypatch.setattr(study.cap,"verify_release",lambda doc:dict(verify(doc),qd_rad_s=[0.]*6))
    with pytest.raises(ValueError,match="release or geometry"):
        study.audit()
