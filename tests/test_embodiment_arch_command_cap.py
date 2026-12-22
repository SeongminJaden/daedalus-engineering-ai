import json
import pytest
from projects.manipulator import embodiment_arch_command_cap as cap


def test_exact_reproduction_and_archived_clamp():
    path=cap.paired.middle.prior.previous.adapter.ROOT/"embodiment-arch-command-cap-v1.json"
    assert cap.study(3.)==json.loads(path.read_text())
    assert all(j["exceed_count"]==0 for t in cap.study(10)["tasks"] for j in t["joints"])


def test_signed_threshold_and_denominator():
    rows=[dict(time_s=i/40,requested_nm=[v]) for i,v in enumerate([-3,3,-4,1])]
    r,=cap.counts(rows,["j"],3)
    assert (r["exceed_count"],r["exceed_fraction"],r["peak_excess_nm"],r["peak_signed_requested_nm"])==(1,.25,1,-4)


@pytest.mark.parametrize("value",[True,-1,float("nan"),float("inf")])
def test_bad_cap(value):
    with pytest.raises(ValueError):
        cap.counts([dict(time_s=0,requested_nm=[0])],["j"],value)
