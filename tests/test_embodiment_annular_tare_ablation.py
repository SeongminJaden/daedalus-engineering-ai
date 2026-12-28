import itertools

import pytest

from projects.manipulator import embodiment_annular_tare_ablation as study


def test_independent_controller_factors_do_not_change_plant():
    spring=study.prior.previous.Spring(.32,.5,1.05,.95)
    for p,k in itertools.product((False,True),repeat=2):
        actual=study.controller_settings(spring,33,p,k)
        assert actual==pytest.approx((.336 if p else .33, .475 if k else .5))
        assert spring.actual(.1)==pytest.approx(.336-.475*.1)


def test_effects_use_only_comparable_two_knot_records():
    rows=[dict(oracle_preload=p,oracle_stiffness=k,observed_ticks=32,value=10+2*p-3*k+p*k)
          for p,k in itertools.product((False,True),repeat=2)]
    assert study.effects(rows,"value")==dict(preload_only_minus_baseline=2,stiffness_only_minus_baseline=-3,interaction=1)
    rows[1]["observed_ticks"]=16
    assert study.effects(rows,"value") is None
