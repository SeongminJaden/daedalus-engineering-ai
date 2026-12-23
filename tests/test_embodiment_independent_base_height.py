import json
from pathlib import Path
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_independent_base_height as m


def test_reproduction_nominal_control_and_stopping():
    report = m.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-base-height-v1.json"
    assert json.loads(json.dumps(report)) == json.loads(path.read_text())
    trials = report["trials"]
    assert all(not t["all_eight_separated"] for t in trials[:-1])
    assert trials[-1]["all_eight_separated"]
    assert all(c["design_sha256"]==c["parent_design_sha256"] for c in trials[0]["cases"])
    assert all(r["common_volume_mm3"] > 0 for c in trials[0]["cases"] for r in c["endpoints"])


def test_only_height_changes_mass_and_knots_are_frozen():
    report = m.study()
    first,last = report["trials"][0],report["trials"][-1]
    delta_mass = 2700*.150*2*.005*(last["base_outer_height_mm"]-90)/1000
    for orig,changed in zip(first["cases"],last["cases"]):
        assert changed["modeled_links_mass_kg"]-orig["modeled_links_mass_kg"] == pytest.approx(delta_mass)
        for a,b in zip(orig["endpoints"],changed["endpoints"]):
            assert a["q_sha256"]==b["q_sha256"] and a["endpoint"]==b["endpoint"]
            assert b["distance_mm"]>0 and b["common_volume_mm3"]==0
