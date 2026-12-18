import pytest

from projects.manipulator import embodiment_fixture_selection_audit as s


def test_reject_cross_arm_and_cross_station():
    r=dict(design_sha256="arm-a",task_sha256="row-1")
    for design,station in (("arm-b","row-1"),("arm-a","row-2")):
        with pytest.raises(ValueError):
            s.identity(r,design,station)


def test_requested_torque_headroom_preserves_clipping():
    run=dict(peak_requested_nm=[12.,5.],clip_counts=[2,0],updates=192,status="completed")
    result=s.actuator(run,["a","b"],[10.,9.])
    assert result["limiting"]["request_margin_nm"]==-2. and result["limiting"]["clip_updates"]==2
    with pytest.raises(ValueError):
        s.actuator(run,["a"],[10.])


def test_archive_rows_match_selected_objective_and_missing_scope():
    d=s.study()
    assert len(d["assignments"])==2 and d["evidence_scope"]["missing"]
    for a in d["assignments"]:
        assert len(a["cells"])==4
        assert a["choice"]["max_position_m"]==max(c["position_m"] for c in a["cells"])
        assert all(c["simulated_output"]["simulated_updates"]==384 for c in a["cells"])
        assert all(c["simulated_output"]["limiting"]["joint"]=="j2_shoulder" for c in a["cells"])
        for t in s.STATIONS:
            z,h=[c for c in a["cells"] if c["task_id"]==t]
            assert z["nominal_path_root_stress_witness"]==h["nominal_path_root_stress_witness"]
