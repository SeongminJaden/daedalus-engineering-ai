import numpy as np

from scripts import tag_turn_guard_view as study


def test_source_selects_clear_view_before_scoring_step():
    result = study.report()
    assert [r["offset_x_m"] for r in result["views"] if r["eligible"]] == [.4]
    assert result["first_clear_offset_m"] == .4
    assert result["views"][0]["visible"] == [0]*9
    assert result["views"][-1]["outside_frame"] == 173
    assert result["step_cell_errors"] == [0,0,0,10,0,10,0,10,0]


def test_selected_rays_clear_fixed_guard_at_its_height():
    blob, base, _ = study.payload.inputs()
    camera = study.camera_at(base, .4)
    center = np.asarray(base["target"])
    eye = np.asarray(camera["eye"])
    probes = study.visibility.probe_targets(blob, camera)
    assert np.allclose(probes[:,:,1], center[1])
    crossing = eye + (probes-eye)*5/6
    assert np.min(crossing[:,:,0]-center[0]) > .035
