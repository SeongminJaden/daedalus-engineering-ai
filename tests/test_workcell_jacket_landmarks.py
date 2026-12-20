import json

import pytest

from scripts import workcell_jacket_landmarks as study


def test_landmark_constraints_and_disagreement():
    assert study.estimate((0,80),(.04,80.16),.03)==pytest.approx((.1,.1))
    assert study.estimate((0,80),(.04,80.17),.03) is None
    assert study.estimate((0,80),(.04,80.04),.03)==pytest.approx((-.02,.1))
    with pytest.raises(ValueError):
        study.estimate((0,80),(float("nan"),80),.03)


def test_landmark_counts_and_association_grid():
    groups = study.windows()
    for method in ("intersection","midpoint"):
        assert sum(n for (m,_,_),n in groups.items() if m==method)==16
    assert all(lo<=study.SHIFT<=hi for m,lo,hi in groups if m=="intersection")
    data = study.study()
    assert data==json.loads((study.ROOT/"workcell-jacket-landmarks-v1.json").read_bytes())
    for c in data["cases"]:
        a,b = c["midpoint"],c["intersection"]
        assert sum(a.values())==sum(b.values())==(40 if c["repeat"] else 160)*256*16
        assert b["wrong"]==b["inconsistent"]==0
        assert a["wrong"]>0 and b["correct"]>a["correct"]
