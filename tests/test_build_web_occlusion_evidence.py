import pytest

from scripts.build_web_occlusion_evidence import observations, packet
from scripts.bind_beta_evidence_receipt import bind


def test_observations_separate_views_and_mechanisms():
    rows = [dict(view="elevated",transitions={"occluded_to_visible":25}),
            dict(view="original",transitions={"visible_to_occluded":2,"visible_to_target_miss":1})]
    assert observations(rows) == [
        dict(view="elevated",mechanism="source_occlusion_lost",rays=25),
        dict(view="original",mechanism="source_visibility_lost",rays=3)]


def test_packet_is_bound_to_source_and_never_claims_service(monkeypatch):
    a, b = "a"*64, "b"*64
    monkeypatch.setattr("scripts.build_web_occlusion_evidence.compare",
                        lambda blob:dict(source_sha256=a,supplied_sha256=b,status="measured",rows=[]))
    p = packet(b"synthetic")
    assert p["service_provenance"] is p["credit_debit"] is None
    receipt = dict(schema="daedalus.beta_run_receipt.v1",track="web",run_id="synthetic",
                   input_sha256=a,output_sha256=b,status="completed",build="test",
                   preset="test",receipt_reference="test",elapsed_seconds=1,
                   quoted_credits=0,posted_debit=0)
    assert bind(p,receipt,a,"web")["status"] == "fields_match"
    unresolved = dict(p,measurement=dict(status="unresolved"))
    assert "local_measurement_unresolved" in bind(unresolved,receipt,a,"web")["blockers"]
    with pytest.raises(ValueError,match="Packet input"):
        bind(p,dict(receipt,input_sha256="c"*64),"c"*64,"web")


def test_diagnostics_separate_missing_screen_from_pin_motion():
    from scripts.build_web_occlusion_evidence import diagnose
    from scripts.prepare_web_occlusion_workcell import prepare, digest

    source, omitted = prepare()
    def measure(blob):
        return dict(status="measured",source_sha256=digest(source),supplied_sha256=digest(blob))
    same = diagnose(source,measure(source))
    missing = diagnose(omitted,measure(omitted))
    assert same["screen_bound_error_mm"] == 0
    assert not missing["screen_name_resolved"] and missing["screen_bound_error_mm"] is None
    assert all(v == 0 for v in missing["pin_motion_error_mm"].values())
    with pytest.raises(ValueError,match="does not match"):
        diagnose(source,measure(omitted))


def test_real_omission_packet_keeps_geometry_and_motion_separate():
    from scripts.prepare_web_occlusion_workcell import prepare

    _, omitted = prepare()
    report = packet(omitted, include_diagnostics=True)
    assert dict(view="elevated",mechanism="source_occlusion_lost",rays=25) in report["observations"]
    assert report["diagnostics"]["screen_name_resolved"] is False
    assert all(v == 0 for v in report["diagnostics"]["pin_motion_error_mm"].values())


def test_clearance_is_optional_and_bound_to_same_assets(monkeypatch):
    a, b = "a"*64, "b"*64
    monkeypatch.setattr("scripts.build_web_occlusion_evidence.compare",
                        lambda blob:dict(source_sha256=a,supplied_sha256=b,status="measured",rows=[]))
    clearance = dict(source_sha256=a, supplied_sha256=b, status="unresolved", rows=[])
    monkeypatch.setattr("scripts.audit_web_screen_clearance.compare", lambda blob: clearance)
    assert "screen_clearance" not in packet(b"synthetic")
    assert packet(b"synthetic", include_clearance=True)["screen_clearance"]["status"] == "unresolved"
    clearance["supplied_sha256"] = "c"*64
    with pytest.raises(ValueError, match="Clearance measurement"):
        packet(b"synthetic", include_clearance=True)


def test_sweep_packet_rejects_mismatched_assets(monkeypatch):
    monkeypatch.setattr("scripts.build_web_occlusion_evidence.compare",
                        lambda blob:dict(source_sha256="a"*64,supplied_sha256="b"*64,rows=[]))
    monkeypatch.setattr("scripts.bound_web_screen_sweep.bound",
                        lambda blob:dict(status="bounded",source_sha256="a"*64,supplied_sha256="c"*64))
    with pytest.raises(ValueError, match="Sweep measurement"):
        packet(b"synthetic", include_sweep=True)


def test_connectivity_packet_rejects_mismatched_assets(monkeypatch):
    monkeypatch.setattr("scripts.build_web_occlusion_evidence.compare",
                        lambda blob:dict(source_sha256="a"*64,supplied_sha256="b"*64,rows=[]))
    monkeypatch.setattr("scripts.audit_web_screen_connectivity.compare",
                        lambda blob:dict(source_sha256="a"*64,supplied_sha256="c"*64))
    with pytest.raises(ValueError, match="Connectivity measurement"):
        packet(b"synthetic", include_connectivity=True)


def test_temporal_packet_rejects_mismatched_assets(monkeypatch):
    monkeypatch.setattr("scripts.build_web_occlusion_evidence.compare",
                        lambda blob:dict(source_sha256="a"*64,supplied_sha256="b"*64,rows=[]))
    monkeypatch.setattr("scripts.audit_web_temporal_visibility.compare",
                        lambda blob:dict(source_sha256="a"*64,supplied_sha256="c"*64))
    with pytest.raises(ValueError, match="Temporal measurement"):
        packet(b"synthetic", include_temporal=True)


def test_scene_bounds_packet_rejects_mismatched_assets(monkeypatch):
    monkeypatch.setattr("scripts.build_web_occlusion_evidence.compare",
                        lambda blob:dict(source_sha256="a"*64,supplied_sha256="b"*64,rows=[]))
    monkeypatch.setattr("scripts.audit_web_scene_bounds.compare",
                        lambda blob:dict(source_sha256="a"*64,supplied_sha256="c"*64))
    with pytest.raises(ValueError, match="Bounds measurement"):
        packet(b"synthetic", include_bounds=True)
