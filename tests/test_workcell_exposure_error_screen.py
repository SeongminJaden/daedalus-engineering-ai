import pytest

from scripts.screen_workcell_exposure_error import screen, CENTERS_S, FPS, TRACKS


def fixture():
    return dict(schema="daedalus.workcell_exposure_comparison.v1", source_sha256="source",
                candidate_sha256="candidate", rows=[
                    dict(fps=fps, midpoint_s=t, node=node, status="sampled",
                         centroid_error_px=.25, source_rms_px=2., candidate_rms_px=1.,
                         rms_difference_px=-1.)
                    for fps in FPS for t in CENTERS_S for node in TRACKS])


def test_blur_loss_can_fail_with_acceptable_centroid():
    report = fixture()
    assert screen(report, .25, 1.)["status"] == "within_caps"
    assert screen(report, .25, .5)["status"] == "failed"
    report["rows"][0] = dict(report["rows"][0], status="unresolved")
    assert screen(report, .25, 1.)["status"] == "unresolved"
    assert screen(report, .25, .5)["counts"] == {"exceeds_caps": 23, "unresolved": 1}


def test_inconsistent_and_duplicate_samples_rejected():
    report = fixture()
    report["rows"][0]["rms_difference_px"] = 1.
    with pytest.raises(ValueError, match="Inconsistent"):
        screen(report, 1., 1.)
    report = fixture()
    report["rows"].append(report["rows"][0])
    with pytest.raises(ValueError, match="Duplicate"):
        screen(report, 1., 1.)
    with pytest.raises(ValueError):
        screen(fixture(), float("nan"), 1.)


def test_missing_sample_cannot_pass():
    report = fixture()
    report["rows"].pop()
    with pytest.raises(ValueError, match="roster"):
        screen(report, 1., 1.)


def test_registered_motion_and_frozen_controls():
    from scripts.prepare_complex_workcell_motion import build
    from scripts.compare_workcell_camera_exposure import compare

    animated, frozen = build()
    same = screen(compare(animated), .5, .25)
    static = screen(compare(frozen), .5, .25)
    assert same["counts"] == {"within_caps": 24}
    assert static["counts"] == {"exceeds_caps": 18, "within_caps": 6}
