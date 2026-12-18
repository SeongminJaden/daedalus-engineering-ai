import json
from zipfile import ZipFile

import numpy as np
import pytest

from scripts.louver_yaw import ROOT, archive, evaluate, limit


def test_matched_louver():
    with ZipFile(ROOT / "app-workcell-001.zip") as inputs:
        source = inputs.read("louver-8.glb")
    ref = json.loads((ROOT / "louver-yaw-350-v1.json").read_bytes())
    assert evaluate(source) == ref["source"]
    assert ref["returned"]["first_contact_deg"] == ref["source"]["first_contact_deg"]
    for a in np.deg2rad(ref["source"]["first_contact_deg"]):
        assert .005 * np.cos(a) - .2 * np.sin(a) == pytest.approx(.00475, abs=2e-9)
    with pytest.raises(ValueError, match="returned"):
        archive(source, source)


def test_extended_end_tab_reduces_yaw_without_changing_straight_gap():
    face = np.array([[.005, .20, 0], [.005, .20, .02], [.006, .20, 0]])
    tab = face + [0, .10, 0]
    assert .04 < limit([face, tab], 0) < .06 < limit([face], 0)
    assert limit([-tab], 0) == limit([tab], 0)
    assert limit([face - [.0055, 0, 0]], 0) == 0
