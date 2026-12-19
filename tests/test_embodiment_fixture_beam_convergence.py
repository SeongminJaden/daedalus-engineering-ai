import json
import pytest
from projects.manipulator import embodiment_fixture_beam_convergence as study
from projects.manipulator.embodiment_fixture_load import ROOT


def test_classical_frequency_against_analytical_and_mesh_refinement():
    archive=json.loads((ROOT/"embodiment-fixture-beam-convergence-v1.json").read_bytes())
    live=study.study()
    for c,old in zip(live["cases"],archive["cases"],strict=True):
        assert (c["scenario"],c["plane"]) == (old["scenario"],old["plane"])
        mesh=c["frequency_hz"]
        assert mesh["32"] == pytest.approx(old["frequency_hz"]["32"],rel=2e-7)
        assert mesh["32"]["classical"] == pytest.approx(c["analytical_classical_hz"],rel=2e-7)
        assert abs(mesh["16"]["both"]/mesh["32"]["both"]-1) < .0001
        assert mesh["32"]["both"] < min(mesh["32"]["rotary_only"],mesh["32"]["shear_only"])
        assert max(mesh["32"]["rotary_only"],mesh["32"]["shear_only"]) < mesh["32"]["classical"]


def test_low_beam_mass_converges_to_static_shear_and_bending_compliance():
    import math
    length,ei,shear=2.,300.,500.
    f=study.frequency(2,length,ei,1e-5,10.,shear=shear)
    expected=1/(2*math.pi*math.sqrt(10*(length**3/(3*ei)+length/shear)))
    assert f == pytest.approx(expected,rel=1e-6)
