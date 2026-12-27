import json
from pathlib import Path

import numpy as np
import pytest

from scripts import review_workcell_bore_sections as review
from scripts import study_workcell_bore_section_control as study


def test_registered_section_control():
    actual = study.audit()
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-bore-section-control-v1.json").read_text())
    assert actual == recorded
    for row in actual["controls"]["subdivided"]["sections"]:
        assert row["source"]["clearance_um"] == pytest.approx(1.91034, abs=.0001)
        assert row["difference_um"] == pytest.approx(0., abs=.0001)
    for row in actual["controls"]["contracted"]["sections"]:
        assert row["candidate"]["clearance_um"] < 0
        assert row["difference_um"] == pytest.approx(-2.9853, abs=.0001)


def test_invalid_or_unmatched_sections_are_not_clearance_passes():
    with pytest.raises(ValueError):
        review.sections(np.zeros((0, 3, 3)), np.zeros(3), 1.)
    source, _ = review.material.build()
    doc, binary = review.material.parse(source)
    p = review.material.binding(doc, binary, review.material.texture.bank.NAMES[0])[0].astype(float)
    v = p.reshape(-1, 3)
    center = (v.min(axis=0)+v.max(axis=0))/2
    rows = review.sections(p + [0.001, 0, 0], center, np.ptp(v[:, 1]))
    assert all(r["status"] == "unresolved" for r in rows)
