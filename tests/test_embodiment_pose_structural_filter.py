import json
import pytest
from projects.manipulator import embodiment_pose_structural_filter as m


def test_registered_example_bytes_and_eligibility():
    d=m.screen(150000.,.5e-6)
    path=m.mid.wall.base.tracking.parent.source.DATA/"embodiment-pose-structural-filter-v1.json"
    assert path.read_bytes()==(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert [(c["change_m"],c["wall_mm"]) for c in d["cases"] if c["status"]=="passes_scenario"]==[(-.02,3.5),(-.02,4)]
    assert all([r["payload_kg"] for r in c["loads"]]==[0.,.125,.25] for c in d["cases"])


def test_missing_and_partial_limits():
    assert all(c["status"]=="unassessed" for c in m.screen()["cases"])
    statuses={c["status"] for c in m.screen(150000.)["cases"]}
    assert statuses=={"unassessed","excluded"}


def test_equality_and_invalid_values():
    cases=m.screen()["cases"]
    stress,tip=[max(r["demands"][key] for r in cases[0]["loads"]) for key in ("peak_root_stress_pa","peak_tip_deflection_m")]
    assert m.screen(stress,tip)["cases"][0]["status"]=="passes_scenario"
    assert m.screen(stress-1,tip)["cases"][0]["status"]=="excluded"
    for v in (float("inf"),float("nan"),-1,True):
        with pytest.raises(ValueError):
            m.screen(v)
