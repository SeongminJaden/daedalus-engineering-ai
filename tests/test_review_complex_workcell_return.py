import json

import pytest

from scripts.check_complex_workcell_bore_resolution import ROOT
from scripts.review_complex_workcell_return import control, review


def test_integrated_precision_control():
    actual = control()
    saved = json.loads((ROOT / "complex-workcell-review-control-v1.json").read_text())
    assert actual == saved
    assert actual["changed_surface_count"] == 36
    assert actual["changed_bushing_topology_count"] == 0
    assert actual["changed_ellipse_signs"] == 864
    assert actual["camera"]["status"] == "sampled"
    assert not actual["service_provenance_verified"]


def test_reject_unknown_source():
    with pytest.raises(ValueError, match="Unknown source"):
        review("unregistered.glb", b"")
