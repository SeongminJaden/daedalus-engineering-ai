import pytest

from scripts.audit_app_winding import audit as winding
from scripts.audit_web_adaptive_pin_pair import audit
from scripts.prepare_complex_workcell_motion import build


def test_winding_detects_local_and_global_inversion():
    rows = winding()["controls"]
    assert rows["identity"]["inconsistent_shared_edges"] == 0
    assert rows["one_face_flipped"]["inconsistent_shared_edges"] == 3
    assert rows["all_faces_inverted"]["inconsistent_shared_edges"] == 0
    assert rows["all_faces_inverted"]["signed_volume_m3"] == pytest.approx(-rows["identity"]["signed_volume_m3"])


def test_pair_bound_partitions_clip():
    r = audit(build()[0], max_depth=0)
    assert r["status"] == "measured"
    assert sum(r["duration_s"].values()) == pytest.approx(1.)
    assert all(x["lower_mm"] <= x["upper_mm"] for x in r["intervals"])
    with pytest.raises(ValueError):
        audit(b"", threshold_mm=-1)
