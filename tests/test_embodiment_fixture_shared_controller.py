import pytest

from projects.manipulator import embodiment_fixture_shared_controller as s


def tables():
    return {task:[dict(role=r,protocol=p,complete=True,dwell_failures=0,max_position_m=1.,max_angle_rad=1.)
                  for r in s.ROLES for p in s.PROTOCOLS] for task in s.STATIONS}


def test_ties_and_full_cross_product_with_single_arm():
    d=s.evaluate(tables())
    assert len(d["overall"]["shared"])==6 and len(d["overall"]["station_specific"])==18
    assert d["overall"]["shared_minus_station_specific"]["max_position_m"]==0


def test_incomplete_station_not_favorable_and_worst_station_failure():
    t=tables()
    t[s.STATIONS[0]][0].update(dwell_failures=1,max_position_m=0.)
    t[s.STATIONS[1]][0].update(dwell_failures=2,max_position_m=0.)
    t[s.STATIONS[0]].pop()
    d=s.evaluate(t)
    a,= [r for r in d["options"] if r["role"]=="baseline" and set(r["protocol_by_station"].values())=={"early_only"}]
    assert a["dwell_failures"]==2 and a["total_dwell_failures"]==3
    assert a not in d["overall"]["shared"]
    assert d["overall"]["shared_complete"]==5 and d["overall"]["station_specific_complete"]==15
    t[s.STATIONS[0]].append(t[s.STATIONS[0]][0])
    with pytest.raises(ValueError):
        s.evaluate(t)


def test_frozen_selection_and_delta_on_both_roles():
    d=s.study()
    shared,=d["overall"]["shared"]
    adaptive,=d["overall"]["station_specific"]
    assert shared["role"]=="baseline" and adaptive["role"]=="candidate"
    assert d["by_arm"]["baseline"]["shared_minus_station_specific"]["max_position_m"]==0.
    assert d["overall"]["shared_minus_station_specific"]["max_position_m"]==pytest.approx(22.9058744364e-6)
