from projects.manipulator import embodiment_arch_shaft_power as work


def test_nested_grid_work_and_concurrent_power():
    d=work.study()
    assert len(d["cases"])==4
    for c in d["cases"]:
        coarse,fine=c["grids"]
        assert fine["peak_concurrent_driving_w"]>=coarse["peak_concurrent_driving_w"]
        assert fine["peak_concurrent_braking_w"]<=coarse["peak_concurrent_braking_w"]
        assert fine["peak_concurrent_driving_w"]<=sum(j["peak_driving_w"] for j in fine["joints"])+1e-12
        assert fine["gross_driving_work_j"]>0>fine["gross_braking_work_j"]
        assert abs(fine["net_work_minus_potential_j"])<1e-6


def test_unresolved_reference_is_unassessed():
    assert work.assess(None,{"all_pass":False},None)["grids"] is None
