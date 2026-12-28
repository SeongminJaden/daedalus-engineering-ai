import pytest

from projects.manipulator import embodiment_annular_spring_bias as study


def test_bias_applied_to_single_observation_before_quantization():
    calls=[]
    def sensor(q):
        calls.append(q)
        return .304
    # A sub-count bias moves the raw signal over a rounding boundary.
    assert study.read_biased(sensor,0)==30
    assert study.read_biased(sensor,.002)==31
    assert calls==[0.,0.]
    with pytest.raises(ValueError):
        study.read_biased(sensor,float("inf"))


@pytest.mark.parametrize("factors,readings", [((.95,1.05),[30,28,32]), ((1.05,.95),[34,32,36])])
def test_registered_bias_changes_only_compensation(factors,readings):
    plant=study.previous.Spring(.32,.5,*factors)
    physical=plant.actual(.1)
    assert list(study.PAIRS).count(factors)==1
    for bias,expected in zip(study.BIASES_NM,readings,strict=True):
        controller=study.calibration.Controller(study.read_biased(plant.actual,bias),.5)
        assert controller.reading_counts==expected
        assert controller.compensate(.1)==pytest.approx(expected*.01-.05)
        assert plant.actual(.1)==physical
