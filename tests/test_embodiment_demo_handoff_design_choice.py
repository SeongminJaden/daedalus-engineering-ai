import json
import math

import pytest
from projects.manipulator import embodiment_demo_handoff_design_choice as study

ARCHIVE = study.prior.gate.data/"embodiment-demo-handoff-design-choice-v1.json"


def test_reproduce_sources_and_shared_boundary():
    d = study.study()
    assert (json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode() == ARCHIVE.read_bytes()
    for c in d["candidates"]:
        a,b = (c["branches"][p]["samples"] for p in ("clone","teacher"))
        assert a[0]==b[0] and len(a)==len(b)==22
        assert [r["tick"] for r in a]==[r["tick"] for r in b]==list(range(6,28))
        assert max(r["elbow_projection_error_nm"] for r in a+b) < 1e-8
        assert c["worst"]["peak_stress_pa"] == max(r["peak_stress_pa"] for r in a+b)


def test_constraint_transitions_and_unassessed_hardware():
    d = json.loads(ARCHIVE.read_bytes())
    candidates = d["candidates"]
    expected = [[.02],[0.],[-.02]]
    for i,r in enumerate(d["attained_boundaries"]):
        assert r["minimizing_changes_m"]==expected[i]
        below = math.nextafter(r["cap_m"],0.)
        assert study.choose(candidates,below)["minimizing_changes_m"]==(expected[i-1] if i else [])
    assert d["registered"]["cap_m"]==.005 and d["registered"]["minimizing_changes_m"]==[-.02]
    assert d["caller"] is None


def test_no_candidate_invalid_budget_and_tied_objectives():
    rows = [dict(change_m=g,worst={"terminal_error_m":.004,"error_integral_m_s":.1}) for g in (.02,0.)]
    assert study.choose(rows,.004)["minimizing_changes_m"]==[.02,0.]
    assert study.choose(rows,0)["eligible_changes_m"]==[]
    for invalid in (-1,True,float("nan"),float("inf")):
        with pytest.raises(ValueError):
            study.choose(rows,invalid)
