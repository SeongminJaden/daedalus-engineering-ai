import pytest
from projects.manipulator import embodiment_trend_residual_policy as exp


def test_fit_with_only_registered_training_sources(tmp_path):
    for name,_ in (exp.prior.adapter.TRAIN,exp.prior.SLIDES,exp.prior.CUBE):
        (tmp_path/name).symlink_to(exp.fmt.ROOT/name)
    rows,frozen,model,radial=exp.training(tmp_path)
    assert len(rows)==32 and model["body"]["gain"]==pytest.approx(1.)
    assert model["body"]["radius_m"]==frozen["body"]["radius_m"]
    assert exp.predict(model,[.3,0,0]) is None
    with pytest.raises(ValueError,match="Training"):
        exp.fit(rows[:-1],frozen)
    model["body"]["gain"]=1.1
    with pytest.raises(ValueError,match="seal"):
        exp.predict(model,[.01,0,0])


def test_training_overlap_withholds_all_modes():
    rows,frozen,adapted,radial=exp.training(exp.fmt.ROOT)
    case=exp.score([rows[0]],rows,frozen,adapted,radial)["rows"][0]
    assert not case["eligible"]
    assert all(v is None for v in case["commands_m"].values())


def test_disjoint_task_scores_and_deterministic_report():
    r=exp.report()
    assert exp.fmt.digest(r)==exp.fmt.digest(exp.report())
    for name,count in (("cap_plunger",18),("dowel_gauge",2)):
        g=r["groups"][name]
        assert g["summary"]["trend_kernel"]["issued"]==count
        assert g["summary"]["trend_kernel"]["max_error_m"]<1e-12
        assert g["summary"]["radial"]["max_error_m"]<1e-12
        assert g["summary"]["kernel"]["mean_error_m"]>1e-4
        assert all(row["physical_outcome"] is None for row in g["rows"])
