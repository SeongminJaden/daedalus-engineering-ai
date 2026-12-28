import numpy as np
import pytest

from projects.manipulator import embodiment_annular_spring as study


def test_restoring_sign_corner_bounds_and_interior():
    q=np.array([-1.,0.,1.])
    t=np.array([.1,1.,2.])
    r=study.screen(q,t,1.,2.,.5,4.,4.)
    for p in np.linspace(1.8,2.2,7):
        for k in np.linspace(.45,.55,7):
            spring=p-k*q
            assert spring.min() >= r["minimum_support_nm"]-1e-12
            assert np.sqrt(np.mean((t-spring)**2)) <= r["worst_rms_nm"]+1e-12
            assert max(abs(t-spring)) <= r["worst_peak_nm"]+1e-12
    assert r["minimum_support_nm"] == pytest.approx(1.8-.55)
    assert r["passed"]


def test_terminal_support_and_peak_failures_are_retained():
    r=study.screen([0],[3],2.,1.,.5,10.,1.,0,0)
    assert r["failed_gates"]==["peak","positive_support"]
    with pytest.raises(ValueError):
        study.screen([0],[1],0,1,-1,3,3)


def test_registered_selection_and_full_roster():
    d=study.report()
    assert d["selected"]==[.32,.5]
    assert len(d["roster"])==6 and sum(r["passed"] for r in d["roster"])==4
    assert all(r["arms"]["145.462_mm"]["failed_gates"]==["rms"] for r in d["roster"] if not r["passed"])
