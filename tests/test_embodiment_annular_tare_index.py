import pytest

from projects.manipulator import embodiment_annular_tare_index as study


def test_first_run_uses_registered_worst_case():
    d=study.io.read(study.io.ROOT,*study.SOURCE)
    f,e=study.donor(d)
    assert f==[1.05,.95] and e["counts"]==33
    e["trace_sha256"]="changed"
    with pytest.raises(ValueError):
        study.donor(d)


def test_arc_failure_blocks_successors_without_simulating():
    d=study.io.read(study.io.ROOT,*study.SOURCE)
    _,e=study.donor(d)
    ring=study.io.read(study.io.ROOT,*study.previous.returning.ARC)
    case=ring["cases"]["145.462_mm"]
    def no_move(*args):
        pytest.fail("Failed arc must withhold next segment")
    rows,end=study.continue_index(e["run"],case["segments"],case["start"],no_move,
                                   lambda _:dict(max_arc_distance_m=.000501),
                                   ring["plan"]["caps"],1.,.0005)
    assert end is None and [r["status"] for r in rows]==["failed"]+["blocked_predecessor"]*3
    assert all(r["run"] is None for r in rows[1:])


def test_real_first_terminal_state_is_passed_to_second():
    d=study.io.read(study.io.ROOT,*study.SOURCE)
    _,e=study.donor(d)
    case=study.io.read(study.io.ROOT,*study.previous.returning.ARC)["cases"]["145.462_mm"]
    class Checked(Exception):
        pass
    def inspect(state,*_):
        assert state=={k:e["run"]["trace"][-1][k] for k in case["start"]}
        raise Checked()
    with pytest.raises(Checked):
        study.continue_index(e["run"],case["segments"],case["start"],inspect,
                             lambda _:dict(max_arc_distance_m=.0001),
                             dict(mass_kg=1.2,requested_torque_nm=3.7,stress_pa=92000),1.,.0005)
