from scripts.build_web_motion_evidence import packet
from scripts.prepare_complex_workcell_motion import build


def test_source_and_frozen_controls_separate_motion_from_geometry():
    animated, frozen = build()
    good = packet(animated, .1, 1.)
    assert all(t["within_screen"] for t in good["tracks"].values())
    assert all(r["status"] == "within_screen" for r in good["bore_sections"])
    assert not good["topology"]["missing_nodes"]
    bad = packet(frozen, .1, 1.)
    assert all(not t["within_screen"] for t in bad["tracks"].values())
    assert all(r["status"] == "within_screen" for r in bad["bore_sections"])
    assert bad["service_provenance"] is bad["credit_debit"] is None
