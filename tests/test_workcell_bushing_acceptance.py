import json
from pathlib import Path

from scripts import review_workcell_bushing_acceptance as gate
from scripts import study_workcell_bushing_acceptance as study


def test_registered_controls_and_distinct_failures():
    actual = study.audit()
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-bushing-acceptance-v1.json").read_text())
    assert actual == recorded
    controls = actual["controls"]
    assert controls["identity"]["decision"]["status"] == "pass_sampled"
    assert controls["subdivided"]["decision"]["status"] == "pass_sampled"
    for name, reason in (("contracted", "bore clearance"), ("localized_material", "texture witness")):
        assert controls[name]["decision"]["status"] == "fail"
        assert any(reason in failure for failure in controls[name]["decision"]["failures"])


def test_invalid_input_and_incomplete_roster_are_unresolved():
    source, _ = gate.surface.material.build()
    assert gate.review(source, b"truncated")["decision"]["status"] == "unresolved"
    empty = dict(nodes={})
    assert gate.decide(empty, empty, empty, empty)["status"] == "unresolved"
