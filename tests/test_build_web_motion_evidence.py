from scripts.build_web_motion_evidence import packet
from scripts.prepare_complex_workcell_motion import build


def test_source_and_frozen_controls_separate_motion_from_geometry():
    animated, frozen = build()
    good = packet(animated, .1, 1.)
    assert all(t["within_screen"] for t in good["tracks"].values())
    assert all(r["status"] == "within_screen" for r in good["bore_sections"])
    assert not good["topology"]["missing_nodes"]
    assert good["pin_timing"]["second_minus_first_start_s"] == .25
    bad = packet(frozen, .1, 1.)
    assert bad["pin_timing"]["overlap_s"] == 0
    assert all(not t["within_screen"] for t in bad["tracks"].values())
    assert all(r["status"] == "within_screen" for r in bad["bore_sections"])
    assert bad["service_provenance"] is bad["credit_debit"] is None


def test_optional_visibility_is_bound_to_supplied_blob(monkeypatch):
    import scripts.audit_web_lift_visibility as visibility

    animated, _ = build()
    calls = []
    def stub(blob):
        calls.append(blob)
        return {"status": "test"}
    monkeypatch.setattr(visibility, "compare", stub)
    assert "lift_visibility" not in packet(animated, .1, 1.)
    assert not calls
    assert packet(animated, .1, 1., lift_visibility=True)["lift_visibility"]["status"] == "test"
    assert calls == [animated]
