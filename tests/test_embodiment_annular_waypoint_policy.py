import numpy as np
import pytest
from projects.manipulator import embodiment_annular_waypoint_policy as study


def test_opposite_directions_share_observation_but_require_different_commands():
    a,b=study.dataset(study.TEST)[:2]
    assert a["delta_m"]==b["delta_m"] and a["direction"]==-b["direction"]
    assert np.linalg.norm(np.subtract(a["label_m"],b["label_m"]))==pytest.approx(.060)
    m=study.fit(study.dataset(study.TRAIN))
    for r in (a,b):
        assert np.allclose(study.predict(m,r["delta_m"],r["direction"]),r["label_m"])


def test_no_test_fit_or_unbounded_commands():
    with pytest.raises(ValueError,match="training"):
        study.fit(study.dataset(study.TEST))
    m=study.fit(study.dataset(study.TRAIN))
    assert study.predict(m,[.1,0.,0.],1) is None
    assert study.predict(m,[.06,0.,.002],1) is None
    with pytest.raises(ValueError,match="direction"):
        study.predict(m,[.06,0.,0.],0)


def test_paired_denominator_and_radial_bound():
    r=study.report()
    assert r==study.report()
    s=r["scores"]
    assert s["conditioned"]["total"]==24 and s["conditioned"]["issued"]==12
    assert s["conditioned"]["support_abstentions"]==12 and s["radial"]["issued"]==24
    assert s["trained_scalar"]["common_issued"]==12
    assert s["trained_scalar"]["mean_common_error_m"]==pytest.approx(.030)
    assert all(v["physical_result"] is None for v in r["rows"])
