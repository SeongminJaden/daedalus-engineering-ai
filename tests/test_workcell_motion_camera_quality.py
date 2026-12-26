from scripts import review_workcell_motion_camera_quality as study


def frame(t):
    row = dict(source_cells=2, retained_cells=2, lost_cells=0, gained_cells=0,
               max_paired_depth_error_mm=0.)
    return dict(time_s=t, status="measured", rows=[dict(row, view=v, target=n, status="sampled")
                for v in study.camera.VIEWS_USED for n in study.camera.TRACKS])


def test_camera_gate_missing_and_changed_samples():
    frames = [frame(t) for t in study.TIMES]
    assert study.camera_gate(frames) == "pass"
    frames[0]["rows"][0]["lost_cells"] = 1
    assert study.camera_gate(frames) == "fail"
    assert study.camera_gate(frames[:1]) == "unresolved"
    frames = [frame(t) for t in study.TIMES]
    frames[0]["rows"][0]["source_cells"] = 0
    assert study.camera_gate(frames) == "unresolved"


def test_registered_motion_quality():
    source, frozen = study.build()
    a, b = study.audit(source), study.audit(frozen)
    assert a["decision"] == "pass"
    assert b["decision"] == "fail" and not b["gates"]["motion"]
    assert a["source_sha256"] == b["source_sha256"]
