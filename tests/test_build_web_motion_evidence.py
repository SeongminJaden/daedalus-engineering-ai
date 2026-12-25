from scripts.build_web_motion_evidence import packet
from scripts.bind_beta_evidence_receipt import bind
from scripts.prepare_complex_workcell_motion import build


def test_source_and_frozen_controls_separate_motion_from_geometry():
    animated, frozen = build()
    good = packet(animated, .1, 1.)
    assert all(t["within_screen"] for t in good["tracks"].values())
    assert all(r["status"] == "within_screen" for r in good["bore_sections"])
    assert not good["topology"]["missing_nodes"]
    assert good["pin_timing"]["second_minus_first_start_s"] == .25
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", run_id="local-test",
                   input_sha256=good["source_motion_sha256"], output_sha256=good["supplied_sha256"],
                   status="completed", build="local", preset="identity", receipt_reference="synthetic",
                   elapsed_seconds=1, quoted_credits=0, posted_debit=0)
    assert bind(good, receipt, receipt["input_sha256"], "web")["status"] == "fields_match"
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


def test_optional_capture_uses_supplied_blob(monkeypatch):
    import scripts.audit_web_capture_return as capture

    animated, _ = build()
    calls = []
    def stub(blob):
        calls.append(blob)
        return {"status": "test"}
    monkeypatch.setattr(capture, "compare", stub)
    assert "capture" not in packet(animated, .1, 1.)
    assert packet(animated, .1, 1., capture=True)["capture"]["status"] == "test"
    assert calls == [animated]


def test_optional_joint_visibility_uses_supplied_blob(monkeypatch):
    import scripts.audit_web_joint_visibility as joint

    animated, _ = build()
    calls = []

    def stub(blob):
        calls.append(blob)
        return {"status": "test"}

    monkeypatch.setattr(joint, "audit", stub)
    assert "joint_visibility" not in packet(animated, .1, 1.)
    assert packet(animated, .1, 1., joint_visibility=True)["joint_visibility"]["status"] == "test"
    assert calls == [animated]


def test_joint_visibility_identity_packet_binds_real_asset():
    animated, _ = build()
    evidence = packet(animated, .1, 1., joint_visibility=True)
    joint = evidence["joint_visibility"]
    assert joint["status"] == "measured"
    assert joint["source_sha256"] == evidence["source_motion_sha256"]
    assert joint["supplied_sha256"] == evidence["supplied_sha256"]
    assert all(.5 in times["supplied"] for times in joint["joint_ready_times_s"].values())
