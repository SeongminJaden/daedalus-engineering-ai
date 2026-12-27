import copy
import pytest
from projects.manipulator import embodiment_route_horizon_design_choice as study


def test_execution_horizon_changes_decision_not_motion_history():
    report=study.audit()
    for name,wall in (("registered","3.59"),("91kPa","3.61")):
        scenarios=report["decisions"][name]
        assert scenarios["prefix"]["combined"]["selected"]==scenarios["separate_jobs"]["combined"]["selected"]==wall
        assert scenarios["continuous_route"]["combined"]["selected"] is None
        assert all(x["frozen"]["selected"] is None for x in scenarios.values())
        for w in ("3.59","3.61"):
            cell=scenarios["continuous_route"]["combined"]["designs"][w]
            assert cell["completion_status"]=="not_completed" and cell["full_required_motion_s"] is None
            assert cell["observed_motion_s"]==2. and cell["tasks"]["sequential_lattice"]["source_status"]=="abstained"
            assert scenarios["separate_jobs"]["combined"]["designs"][w]["full_required_motion_s"]==4.
            assert report["handoffs"][w]["combined"]["support_violation_m"]>.005
            assert report["handoffs"][w]["frozen"]["handoff_sha256"] is None


def test_refuse_borrowed_suffix_and_mismatched_handoff():
    root=study.io.choice.ROOT
    s,route=[study.io.read(root,r) for r in (study.strat.STRATA,study.ROUTE)]
    data=study.strat.augment(study.prior.inventory(root),s,{w:study.io.read(root,r) for w,r in study.prior.RELEASES.items()})
    for key,val in (("state",None),("second_physical_passed",True)):
        modified=copy.deepcopy(route)
        modified["rows"][0]["branches"]["combined"][key]=val
        with pytest.raises(ValueError):
            study.join(copy.deepcopy(data),modified,s)
    result=study.decide(data,data["models"]["combined"],"continuous_route",study.prior.CAPS)
    assert result["selected"] is None
    assert all(x["completion_status"]=="unknown" for x in result["designs"].values())
