from dataclasses import fields

import pytest

from projects.manipulator import embodiment_annular_spring_calibration as study


@pytest.mark.parametrize("raw,expected",[(.288,29),(.352,35),(.285,29),(-.285,-29)])
def test_sensor_quantizes_single_signed_zero_angle_reading(raw,expected):
    angles=[]
    def sensor(angle):
        angles.append(angle)
        return raw
    assert study.read_at_zero(sensor)==expected and angles==[0.]


def test_controller_cannot_distinguish_within_bin_preload_or_stiffness():
    a=study.previous.Spring(.32,.5,.9,.9)
    b=study.previous.Spring(.321,.5,.9,1.1)
    c,d=[study.Controller(study.read_at_zero(p.actual),.5) for p in (a,b)]
    assert c==d
    assert {f.name for f in fields(c)}=={"reading_counts","nominal_stiffness"}
    assert c.compensate(.1)==pytest.approx(.29-.05)
    assert a.actual(.1)!=b.actual(.1)


def test_rejects_invalid_measurement():
    with pytest.raises(ValueError):
        study.read_at_zero(lambda _:float("nan"))
    with pytest.raises(ValueError):
        study.Controller(.288,.5)
