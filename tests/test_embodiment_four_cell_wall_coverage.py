import pytest
from projects.manipulator import embodiment_four_cell_wall_coverage as study


def test_discrete_coverage_and_known_failure():
    report=study.audit()
    results=report["decisions"]["registered"]
    assert results["nominal"]["eligible"]==["3.60","3.66"]
    assert results["lower_at_original_indicator"]["eligible"]==["3.60"]
    for key,required in (("lower_at_every_cell",8),("both_at_every_cell",12)):
        result=results[key]
        assert result["selected"] is None
        for wall,observed in (("3.60",5),("3.66",4)):
            row=result["designs"][wall]
            assert (row["status"],row["observed"],row["required"])==("unknown",observed,required)
        samples=result["designs"]["3.60"]["samples"]
        assert sum(r["task_trace"] is not None for r in samples)==1
        assert samples[0]["margins"]["stress_pa"]==pytest.approx(23.83163572225)
    stressed=report["decisions"]["stress_reserve"]["both_at_every_cell"]["designs"]
    assert stressed["3.60"]["status"]=="ineligible" and stressed["3.66"]["status"]=="unknown"
    assert stressed["3.60"]["samples"][0]["margins"]["stress_pa"]==pytest.approx(-276.16836427775)
    assert all(v["status"]=="ineligible" for v in report["decisions"]["combined_reserve"]["lower_at_every_cell"]["designs"].values())


@pytest.mark.parametrize("bad",["release","wall","source"])
def test_refuse_transplanted_or_mislabelled_sample(bad):
    read=study.split.io.read
    ref=(study.LOW,study.walls.PINS[study.LOW])
    low=read(study.walls.ROOT,ref)
    matched=read(study.walls.ROOT,study.four.contrasts.MATCHED)
    if bad=="release":
        low["release"]["q_rad"][0]+=0.01
    elif bad=="wall":
        low["section_mm"][-1]=3.61
    else:
        low["sources"].clear()
    with pytest.raises(ValueError):
        study.lower_evidence(low,matched)
