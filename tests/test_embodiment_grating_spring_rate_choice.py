import math
import pytest
from projects.manipulator import embodiment_grating_spring_rate_choice as study


def row(t,c,other=0):
    return dict(id="w",shoulder_nm=t,coefficient_m2=c,other_nm=other)


def test_bounds_handle_signed_and_slack_cases():
    for t,c in ((-4,-.5),(4,.5)):
        b = study.bounds([row(t,c)],3)
        assert (b["min_n_m"],b["max_n_m"]) == (2,14)
    assert study.bounds([row(4,0)],3) is None
    assert study.bounds([row(0,0,4)],3) is None
    assert study.bounds([row(0,0)],3)["max_n_m"] is None
    assert study.bounds([row(-4,.5)],3) is None
    with pytest.raises(ValueError):
        study.bounds([row(math.nan,0)],3)


def test_interval_boundaries_against_all_demands():
    r = study.audit()
    rows,cap = r["inputs"],r["shoulder_limit_nm"]
    assert len(rows)==134
    def peak(k):
        return max(max(row["other_nm"],abs(row["shoulder_nm"]-k*row["coefficient_m2"])) for row in rows)
    lo,hi = r["interval"]["min_n_m"],r["interval"]["max_n_m"]
    assert peak(lo)==pytest.approx(cap) and peak(hi)==pytest.approx(cap)
    assert peak(lo-.01)>cap and peak(hi+.01)>cap
    s = r["selected"]
    n = s["spec"]["active_turns"]
    assert n in range(1,31) and s["all_torque_samples_pass"]
    assert peak(s["properties"]["rate_n_m"]) == pytest.approx(s["worst"]["peak_actuator_nm"])
    assert peak(study.spring.properties(dict(s["spec"],active_turns=n+1))["rate_n_m"])>cap
