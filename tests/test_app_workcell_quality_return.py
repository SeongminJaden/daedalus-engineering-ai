from tests.test_review_app_motion_return import fixture
from tests.test_review_app_cloud_bundle import NOW
from scripts import review_app_workcell_quality_return as study


def test_declared_closed_control_preserves_quality():
    b, r, cloud, candidate = fixture()
    result = study.review(b, r, cloud, candidate, NOW)
    assert result["status"] == "declared_bound"
    assert result["quality"]["decision"] == "fail"
    assert not result["quality"]["gates"]["motion"]
    assert result["quality"]["gates"]["camera"] == "fail"
    assert not result["spending_authorized"] and not result["evidence_authenticity_verified"]


def test_unbound_cloud_never_runs_quality(monkeypatch):
    b, r, cloud, candidate = fixture()
    def forbidden(*args, **kwargs):
        raise AssertionError("Quality ran without bound cloud evidence")
    monkeypatch.setattr(study, "audit", forbidden)
    result = study.review(b, r, cloud + b" ", candidate, NOW, bushing_witness=True)
    assert result["status"] == "review_required"
    assert result["blockers"] == ["cloud_receipt_hash_mismatch"]
    assert result["quality"] is None


def test_closed_quantized_control_retains_bushing_witness():
    from scripts.prepare_complex_workcell_motion import build
    from scripts.screen_complex_bushing_quantization import quantize
    b, r, cloud, _ = fixture()
    source, _ = build()
    candidate, _ = quantize(source, 12)
    r["output_sha256"] = study.sha(candidate)
    result = study.review(b, r, cloud, candidate, NOW, bushing_witness=True)
    assert result["status"] == "declared_bound"
    assert result["quality"]["gates"]["geometry"] is False
    assert result["bushing_witness"]["changed_sign_samples"] == 864
