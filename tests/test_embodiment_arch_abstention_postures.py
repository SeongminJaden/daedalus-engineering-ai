import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_arch_abstention_postures as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-abstention-postures-v1.json"


def test_regeneration_without_policy_inference(monkeypatch):
    def forbidden(*args,**kwargs):
        raise AssertionError("unexpected policy inference")
    monkeypatch.setattr(study.prior.mapping.clone,"infer",forbidden)
    d = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(d,sort_keys=True,indent=2)+"\n").encode()


def test_full_roster_and_exact_material_pair_counts():
    d = json.loads(ARCHIVE.read_bytes())
    for c in d["cases"]:
        local = [r for r in c["rows"] if r["attempts"]]
        assert len(local)==7
        for r in local:
            assert len(r["attempts"]) == 3 and r["original_stock"]["nonadjacent_clear"] is False
            assert r["gate"]=="abstained"
            for a in r["attempts"]:
                if a["stock"] is None:
                    assert not a["qualifies"]
                    continue
                assert a["ik"]["retarget_error_m"] <= a["ik"]["position_tolerance_m"]
                pairs = a["stock"]["pairs"]
                assert len(pairs)==15 and sum(not p["adjacent"] for p in pairs)==10
                assert a["qualifies"]==all(p["status"]=="positive_gap" for p in pairs if not p["adjacent"])
            assert r["any_alternate_qualifies"]==any(a["qualifies"] for a in r["attempts"])
        far, = [r for r in c["rows"] if r["name"]=="unreachable_control"]
        assert far["source_ik"]["position_status"]=="outside_reach_bound" and far["attempts"]==[]
        assert sum(r["gate"]=="evaluated" and r["attempts"]==[] for r in c["rows"])==2


def test_seeds_are_independent_and_preserve_source():
    q = [.1,.2,1.4,.4,-.2,.6]
    attempts = dict(study.seeds(q))
    assert len(attempts)==3
    assert attempts["elbow_reflected"] == [.1,.2,-1.4,.4,-.2,.6]
    assert attempts["wrist_pitch_minus"][4] == pytest.approx(-.9)
    assert attempts["wrist_pitch_plus"][4] == pytest.approx(.5)
    assert q == [.1,.2,1.4,.4,-.2,.6]
