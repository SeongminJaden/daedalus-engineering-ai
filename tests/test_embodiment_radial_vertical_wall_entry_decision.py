import json
import pytest
from projects.manipulator import embodiment_radial_vertical_wall_entry_decision as study

CAPS = dict(mass_kg=.36,peak_stress_pa=100000,peak_applied_nm=4.)


def test_registered_frontier_and_inclusive_caps():
    base = study.audit(**CAPS)
    assert base["frontier_wall_mm"] == ["3.5","4.0"]
    thin, thick = [c["objectives"] for c in base["candidates"]]
    assert thin["mass_kg"] < thick["mass_kg"] and thin["peak_applied_nm"] < thick["peak_applied_nm"]
    assert thin["peak_stress_pa"] > thick["peak_stress_pa"]
    assert study.audit(**thin)["frontier_wall_mm"] == ["3.5"]
    assert study.audit(**thick)["frontier_wall_mm"] == ["4.0"]
    assert study.audit(.36,95000,3.5)["frontier_wall_mm"] == []
    assert all(c["status"]=="unknown" for c in study.audit()["candidates"])


def test_missing_observations_and_known_failures_are_preserved():
    src = json.loads(study.SOURCE.read_bytes())
    del src["rows"][0]["by_wall_mm"]["4.0"]
    del src["rows"][1]["by_wall_mm"]["3.5"]["peak_stress_pa"]
    src["rows"][1]["by_wall_mm"]["4.0"]["gates"]["tracking"] = False
    report = study._screen(src,CAPS)
    a,b = report["candidates"]
    assert report["frontier_wall_mm"]==[] and a["status"]=="unknown" and b["status"]=="infeasible"
    assert a["objectives"]["peak_stress_pa"] is None
    assert "vertical_approach-01:missing_run" in b["unknown"] and "vertical_approach-02:tracking" in b["failures"]


def test_exact_ties_survive_and_strict_dominance_removes_candidate():
    src = json.loads(study.SOURCE.read_bytes())
    src["properties"][1]["beam"]["mass_kg"] = src["properties"][0]["beam"]["mass_kg"]
    for row in src["rows"]:
        for k in study.OBJECTIVES[1:]:
            row["by_wall_mm"]["4.0"][k] = row["by_wall_mm"]["3.5"][k]
    assert study._screen(src,CAPS)["frontier_wall_mm"] == ["3.5","4.0"]
    src["properties"][1]["beam"]["mass_kg"] += .001
    assert study._screen(src,CAPS)["frontier_wall_mm"] == ["3.5"]


def test_tamper_duplicate_and_invalid_caps_rejected(tmp_path):
    path = tmp_path/"modified.json"
    path.write_bytes(study.SOURCE.read_bytes()+b" ")
    with pytest.raises(ValueError,match="hash mismatch"):
        study.audit(**CAPS,path=path)
    src=json.loads(study.SOURCE.read_bytes())
    src["rows"].append(src["rows"][0])
    with pytest.raises(ValueError,match="Duplicate"):
        study._screen(src,CAPS)
    with pytest.raises(ValueError,match="caps"):
        study.audit(.36,float("nan"),4.)
