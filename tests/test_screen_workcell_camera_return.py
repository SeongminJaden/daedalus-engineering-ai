import copy
import pytest

from scripts import screen_workcell_camera_return as gate


def camera():
    return dict(grid=gate.GRID, views=list(gate.VIEWS), rows=[
        dict(node=n, view=v, transitions={"visible_to_visible": gate.GRID**2},
             max_paired_visible_depth_error_mm=0.)
        for n in gate.NODES for v in gate.VIEWS])


def test_visibility_and_depth_are_separate_witnesses():
    c = camera()
    assert gate.screen(c, 0)["status"] == "within_sampled_caps"
    c["rows"][0]["transitions"] = {"visible_to_occluded": 1, "occluded_to_visible": 1,
                                    "visible_to_visible": gate.GRID**2-2}
    c["rows"][0]["max_paired_visible_depth_error_mm"] = .2
    result = gate.screen(c, .1)
    assert result["status"] == "failed"
    assert result["witnesses"][0]["reasons"] == [
        "source_visibility_lost", "visibility_added", "depth_cap_exceeded"]


def test_missing_and_invalid_evidence_cannot_pass():
    assert gate.screen(None, 1)["status"] == "unresolved"
    c = camera()
    c["rows"][0].update(transitions={"occluded_to_occluded": gate.GRID**2},
                         max_paired_visible_depth_error_mm=None)
    assert gate.screen(c, 1)["status"] == "unresolved"
    bad = copy.deepcopy(c)
    bad["rows"][1] = bad["rows"][0]
    with pytest.raises(ValueError):
        gate.screen(bad, 1)
    c["rows"][0]["max_paired_visible_depth_error_mm"] = 0
    with pytest.raises(ValueError):
        gate.screen(c, 1)
    for cap in (float("nan"), -1, True):
        with pytest.raises(ValueError):
            gate.screen(None, cap)


def test_track_binding_and_unstarted_app():
    c = camera()
    p = dict(schema="daedalus.web_high_detail_review.v1", track="web",
             source_sha256=gate.PINS[tuple(gate.PINS)[1]], output_sha256="a"*64,
             camera=dict(status="sampled", samples=c["rows"]))
    assert gate.review(p, 1)["status"] == "within_sampled_caps"
    p["source_sha256"] = "b"*64
    with pytest.raises(ValueError):
        gate.review(p, 1)
    assert gate.review(dict(schema="daedalus.app_bound_workcell_pair.v1",
                            status="review_required"), 1)["status"] == "unresolved"
