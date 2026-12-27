import json
from pathlib import Path

import numpy as np
import pytest

from scripts import review_workcell_tilt_margin as review
from scripts import study_workcell_tilt_margin as study


def test_registered_tilt_brackets_and_interference():
    actual = study.audit()
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-tilt-margin-control-v1.json").read_text())
    assert actual == recorded
    clean_input = actual["controls"]["subdivided"]["app_input"]
    fault_input = actual["controls"]["contracted"]["app_input"]
    assert clean_input == fault_input
    assert clean_input["below_reference_limits"]
    for clean, fault in zip(actual["controls"]["subdivided"]["directions"],
                            actual["controls"]["contracted"]["directions"], strict=True):
        for side in ("source", "candidate"):
            bracket = clean[side]
            assert bracket["status"] == "bracketed"
            assert bracket["positive_um"] > 0 >= bracket["nonpositive_um"]
            assert bracket["nonpositive_deg"] - bracket["positive_deg"] <= review.UPPER_DEG/2**review.STEPS + 1e-12
        assert clean["transition_difference_deg"][0] <= 0 <= clean["transition_difference_deg"][1]
        assert fault["candidate"]["status"] == "initial_interference"
        assert fault["transition_difference_deg"] is None


def test_open_mesh_is_not_a_tilt_clearance_result():
    source, _ = review.sections.material.build()
    doc, binary = review.sections.material.parse(source)
    tris = review.sections.material.binding(doc, binary, review.sections.material.texture.bank.NAMES[0])[0]
    v = tris.reshape(-1, 3).astype(float)
    center = (v.min(axis=0)+v.max(axis=0))/2
    assert review.transition(np.delete(tris, 0, axis=0), center, 0.)["status"] == "unresolved"


def test_unbracketed_is_not_a_zero_crossing():
    source, _ = review.sections.material.build()
    doc, binary = review.sections.material.parse(source)
    tris = review.sections.material.binding(doc, binary, review.sections.material.texture.bank.NAMES[0])[0].astype(float)
    v = tris.reshape(-1, 3)
    center = (v.min(axis=0)+v.max(axis=0))/2
    radial = tris[:, :, [0, 2]] - center[[0, 2]]
    radius = np.linalg.norm(radial, axis=2)
    mask = (radius > .0098) & (radius < .0102)
    shifted = tris.copy()
    delta = np.zeros_like(radial)
    delta[mask] = radial[mask]/radius[mask, None]*.00002
    shifted[:, :, 0] += delta[:, :, 0]
    shifted[:, :, 2] += delta[:, :, 1]
    result = review.transition(shifted, center, 0.)
    assert result["status"] == "unbracketed"
