import itertools
import pytest

from projects.manipulator import embodiment_encoder_origin as sweep
from projects.manipulator.embodiment_encoder_sensitivity import quantize


def test_independent_origin_shifts_and_zero_parity():
    data = [dict(q_rad=[0.,1.,-.1],qd_rad_s=[0.,.014,-.007],applied_nm=[.1,.2,.3])]
    assert sweep.quantized_history(data,0.,0.)==quantize(data,sweep.STEP,.01)
    q_shift, = sweep.quantized_history(data,.25,0.)
    v_shift, = sweep.quantized_history(data,0.,.25)
    assert q_shift["q_rad"][0]==pytest.approx(sweep.STEP/4)
    assert v_shift["qd_rad_s"][0]==pytest.approx(.0025)
    assert q_shift["qd_rad_s"]==quantize(data,sweep.STEP,.01)[0]["qd_rad_s"]
    assert v_shift["applied_nm"]==data[0]["applied_nm"]


def test_unpaired_and_tied_sites_do_not_count_as_reversals():
    sites = list(itertools.product(sweep.ORIGINS,repeat=2))
    def arm(values):
        return dict(fits=[dict(position_phase=q,velocity_phase=v,mass_kg=m)
                          for (q,v),m in zip(sites,values)])
    candidates = [.49,.503,None,.5]+[.49]*12
    baseline = [.504,.49,.49,.5]+[.504]*12
    stats = sweep.compare([arm(candidates),arm(baseline)],.5)["summary"]
    for row in stats.values():
        assert row["valid"]==15 and row["missing"]==1 and row["ties"]==1
        assert row["strict_reversals_vs_zero"]==1


@pytest.mark.parametrize("origin",[-.1,1.,float("nan")])
def test_invalid_origin(origin):
    with pytest.raises(ValueError,match="Grid phases"):
        sweep.quantized_history([],0.,origin)
