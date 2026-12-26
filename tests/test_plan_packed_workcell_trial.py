import pytest

from scripts import plan_packed_workcell_trial as plan

OPTIONS = [dict(sha256="a", bytes=10, extension=None, local_pass=True),
           dict(sha256="b", bytes=5, extension="KHR_mesh_quantization", local_pass=True)]


def test_capability_and_history_are_track_specific():
    cap = dict(track="APP", build="synthetic", reference="synthetic evidence", extension_supported=True)
    assert plan.select("APP", cap, OPTIONS, set())["preferred_for_manual_review"] == "b"
    assert plan.select("WEB", None, OPTIONS, set())["preferred_for_manual_review"] == "a"
    assert plan.select("WEB", None, OPTIONS, {"a"})["preferred_for_manual_review"] is None
    with pytest.raises(ValueError):
        plan.select("WEB", cap, OPTIONS, set())
    with pytest.raises(ValueError):
        plan.select("APP", dict(cap, reference=""), OPTIONS, set())


def test_pinned_local_plan_does_not_authorize_a_run():
    result = plan.audit()
    for track in ("WEB", "APP"):
        assert result[track]["preferred_for_manual_review"] is not None
        assert not result[track]["submission_authorized"] and not result[track]["quote_verified"]
        assert result[track]["options"][0]["blockers"] == ["extension_support_unverified"]
