import json
import math
import pytest
from projects.manipulator import embodiment_fixture_root_spring as s
from projects.manipulator.embodiment_fixture_load import ROOT


def test_mesh_convergence_rigid_limit_and_reproducibility():
    out=s.study()
    archive=json.loads((ROOT/"embodiment-fixture-root-spring-v1.json").read_bytes())
    for name,p in out["planes"].items():
        values=[r["frequency_32_hz"] for r in p["cases"]]
        assert values[0]==0 and all(a<b for a,b in zip(values,values[1:]))
        assert values[-1] == pytest.approx(p["rigid_frequency_hz"],rel=2e-5)
        for r,old in zip(p["cases"],archive["planes"][name]["cases"],strict=True):
            assert r["frequency_32_hz"] == pytest.approx(r["frequency_16_hz"],rel=2e-5)
            assert r["frequency_32_hz"] == pytest.approx(old["frequency_32_hz"],rel=2e-7)


def test_tip_dominated_spring_and_beam_series_compliance():
    length,ei,k,tip=2.,300.,10.,10.
    f=s.frequency(1,length,ei,1e-5,tip,root_stiffness_nm_rad=k)
    expected=1/(2*math.pi*math.sqrt(tip*(length**3/(3*ei)+length**2/k)))
    assert f==pytest.approx(expected,rel=2e-6)
    with pytest.raises(ValueError):
        s.frequency(2,length,ei,1.,tip,root_stiffness_nm_rad=-1.)
