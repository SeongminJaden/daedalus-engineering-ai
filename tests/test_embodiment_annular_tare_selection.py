import pytest

from projects.manipulator import embodiment_annular_tare_selection as study


def test_full_domain_requires_fine_only_for_low_build():
    result = study.select("-.020", ".020")
    assert result["selected_step_nm"] == "0.002"
    assert result["cell_count_by_build"] == dict(high_preload=75, low_preload=75)
    coarse = result["options"]["0.005"]
    assert coarse["failed_ids"] == ["low_preload/0.005/0.300"]
    assert len(coarse["failed_cells"]) == 20
    assert study.select("-.020", ".020", ["high_preload"])["selected_step_nm"] == "0.005"


def test_endpoint_inclusion_changes_resolution():
    assert study.select("0", ".0025", upper_closed=False)["selected_step_nm"] == "0.005"
    included = study.select("0", ".0025")
    assert included["selected_step_nm"] == "0.002"
    assert included["options"]["0.005"]["failed_cells"] == [
        dict(build="low_preload", kind="point", cell_bounds_nm=["0.0025", "0.0025"],
             episode_id="low_preload/0.005/0.300")]


@pytest.mark.parametrize("bias,step", [(".0025","0.002"),(".00249","0.005"),("-.0025","0.005"),("-.0024","0.002")])
def test_single_bias_inside_interval_or_on_tie(bias, step):
    result = study.select(bias, bias)
    assert result["selected_step_nm"] == step
    assert all(n == 1 for n in result["cell_count_by_build"].values())


@pytest.mark.parametrize("a,b,kwargs", [
    ("-.02001", "0", {}), ("0", ".0201", {}), ("NaN", "0", {}), ("inf", "1", {}),
    ("0", "-.01", {}), ("0", "0", {"lower_closed":False}), ("0", ".01", {"builds":[]}),
    ("0", ".01", {"builds":["unobserved"]}), ("0", ".01", {"builds":["low_preload"]*2})])
def test_rejects_unsupported_requests(a,b,kwargs):
    with pytest.raises(ValueError):
        study.select(a,b,**kwargs)
