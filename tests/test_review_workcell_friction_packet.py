import pytest
from scripts.review_workcell_friction_packet import review


def packet():
    h = "a"*64
    return dict(schema="daedalus.web_high_detail_review.v1", track="web", run_id="local",
                build="synthetic", settings_sha256=h, source_sha256=h, output_sha256=h,
                bushing_support=dict(source_sha256=h, candidate_sha256=h, acceleration_direction_xz=[1, 0],
                    source=dict(acceleration_interval_m_s2=dict(min_m_s2=0, max_m_s2=14)),
                    candidate=dict(acceleration_interval_m_s2=dict(min_m_s2=0, max_m_s2=5))))


def test_bound_limits_and_mismatch():
    p = packet()
    result = review(p, .6)
    assert result["combined"]["source"]["upper_limit"] == "sliding"
    assert result["combined"]["candidate"]["upper_limit"] == "tipping"
    assert not result["service_defect_established"]
    p["bushing_support"]["candidate_sha256"] = "b"*64
    with pytest.raises(ValueError, match="match"):
        review(p, .6)


def test_incomplete_app_rejected():
    with pytest.raises(ValueError):
        review(dict(schema="daedalus.app_bound_workcell_pair.v1", status="review_required", blockers=[]), .6)


def test_app_bound_identity_and_invalid_interval():
    web = packet()
    h = "a"*64
    app = dict(schema="daedalus.app_bound_workcell_pair.v1", status="declared_bound", blockers=[],
               support_receipt=dict(file="complex-workcell-002.glb", run_id="local", build="synthetic",
                   settings_sha256=h, source_sha256=h, output_sha256=h, cloud_session_id="synthetic-session",
                   cloud_run_id="synthetic-run", cloud_receipt_sha256=h), bushing_support=web["bushing_support"])
    assert review(app, .6)["track"] == "app"
    app["bushing_support"]["candidate"]["acceleration_interval_m_s2"]["max_m_s2"] = float("nan")
    with pytest.raises(ValueError, match="interval"):
        review(app, .6)
