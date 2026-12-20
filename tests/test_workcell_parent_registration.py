import json

import numpy as np
import pytest

from scripts.workcell_parent_registration import CONTROL, anonymous, associate, manifest, study


def test_strip_labels_and_reverse_traversal():
    raw = CONTROL.read_bytes()
    doc = manifest(anonymous(raw))
    assert all("name" not in item for group in ("nodes", "meshes") for item in doc[group])
    assert doc["nodes"][0]["children"] == manifest(raw)["nodes"][0]["children"][::-1]


def test_recover_unnamed_instances_without_recentering_the_pin():
    report = study()
    clean, shifted = report["results"]
    assert clean["registered"] == shifted["registered"] == 36
    assert clean["blocked"] == [] and clean["minimum_clearance_um"] > 396
    assert shifted["blocked"] == ["bushing-1-7"]
    assert shifted["maximum_center_error_um"] == pytest.approx(500)
    named = json.loads(CONTROL.with_name("workcell-parent-isolation-v1.json").read_bytes())
    assert shifted["minimum_clearance_um"] == pytest.approx(named["results"][-1]["target_clearance_um"])
    archived = json.loads(CONTROL.with_name("workcell-parent-registration-v1.json").read_bytes())
    assert shifted["blocked"] == archived["results"][1]["blocked"]


@pytest.mark.parametrize("positions, observed", [
    ([0, 70], [0]), ([0, 70], [0, 0]), ([0, 70], [0, 72]), ([0, 1.5], [.75, 1.5]),
])
def test_missing_duplicate_distant_or_ambiguous_placements(positions, observed):
    def points(values):
        return np.array([[x, 0, 0] for x in values]) / 1000

    with pytest.raises(ValueError):
        associate(dict(enumerate(points(positions))), points(observed))
