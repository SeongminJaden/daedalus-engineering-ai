import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_frame_busbar_transfer as study


@pytest.fixture(scope="module")
def doc():
    p=os.environ.get("FRAME_BUSBAR_REPORT")
    return json.loads(Path(p).read_text()) if p else study.audit()


def test_fixed_target_and_history(doc):
    p=doc["registration"]
    assert p["goal_m"]==[.419,.117,.074] and p["ticks"]==24
    assert study.io.digest(p)==doc["registration_sha256"]
    for d in doc["decisions"].values():
        g=d["gate"]
        if g is not None and (g["historical_goal_gap_m"]<.020 or min(g["training_goal_gap_m"],g["training_delta_gap_m"])<.004):
            assert d["status"]=="geometry_excluded" and d["execution"] is None


def test_actual_handoff_and_gates(doc):
    old=study.io.pinned(study.SOURCE)
    for k,d in doc["decisions"].items():
        pred=old["runs"][old["decisions"][k]["execution"]]
        assert doc["registration"]["release_sha256"][k]==study.io.digest(pred["end"])
        if d["execution"]:
            w=doc["runs"][d["execution"]]
            assert d["gate"]["admitted"] and w["start"]==pred["end"]
            if w["run"]:
                assert study.io.digest(w["run"]["trace"])==w["run"]["trace_sha256"]
                assert (d["status"]=="passed")==all(w["checks"].values())


def test_counterfactual_is_separate_from_policy_and_uses_same_seed(doc):
    rows=doc["static_counterfactual"]
    if rows is not None:
        assert not doc["runs"] and all(d["command_m"] is None for d in doc["decisions"].values())
        assert [r["length_case"] for r in rows]==["short","nominal"]
        assert rows[0]["seed_rad"]==rows[1]["seed_rad"]
        assert all(r["policy_action"] is None and r["dynamic_result"] is None for r in rows)
        for r in rows:
            e=r["stationary_endpoint"]
            if e is not None:
                assert e["eligible"]==all(e["checks"].values())
                assert e["checks"]["mass"]==(r["mass_kg"]<=doc["registration"]["caps"]["mass_kg"])
