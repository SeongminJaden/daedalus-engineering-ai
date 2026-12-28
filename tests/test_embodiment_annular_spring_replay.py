from copy import deepcopy

import pytest

from projects.manipulator import embodiment_annular_spring_replay as study


def test_nominal_compensation_and_restoring_mismatch_have_distinct_signs():
    s=study.Spring(.32,.5,.9,1.1)
    q=.2
    demand=3.
    motor=demand-s.nominal(q)
    assert motor==pytest.approx(2.78)
    assert motor+s.actual(q)==pytest.approx(2.958)
    assert s.actual(q+.001)<s.actual(q)
    matched=study.Spring(.32,.5,1.,1.)
    assert motor+matched.actual(q)==pytest.approx(demand)


@pytest.mark.parametrize("field",["applied_nm","requested_nm"])
def test_baseline_parity_rejects_modified_motor_commands(field):
    src=study.io.read(study.io.ROOT,*study.returning.ARC)["cases"]["145.462_mm"]["segments"][0]["run"]
    changed=deepcopy(src)
    study.verify_control(changed,src)
    changed["trace"][1]["command"][field][1]+=.001
    with pytest.raises(ValueError,match="Unassisted"):
        study.verify_control(changed,src)
