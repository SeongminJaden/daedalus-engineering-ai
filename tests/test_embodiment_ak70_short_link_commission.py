import pytest
from projects.manipulator import embodiment_ak70_short_link_commission as trial


def test_unreachable_commissioning_datum_withholds_both_tasks(monkeypatch):
    prep = trial.io.pinned(trial.loaded.enc.cam.seq.prior.replay.source.parent.PREP)
    expected = prep["cases"]["short"]["target_tcp_m"]
    def failed(arm,goal,seed,*limits):
        assert goal == expected
        assert arm.link("forearm").length_m == pytest.approx(.12546153846153848)
        return dict(position_status="unreachable",within_joint_limits=False)
    bc = trial.loaded.enc.cam.seq.prior.static.dowel.sim.source.radial.bc
    monkeypatch.setattr(bc,"solve_position",failed)
    monkeypatch.setattr(trial.loaded.cube.adapter,"predict",lambda *a:pytest.fail("Unreleased policy query"))
    r = trial.report()
    assert r["plan"]["commission_goal_m"] == expected and not r["commissioning"]
    assert r["release"] is None and all(v["run"] is None for v in r["tasks"].values())


def test_failed_movement_cannot_release_changed_design(monkeypatch):
    prior = trial.io.pinned(trial.control.SOURCE)
    def over_budget(arm,controller,stock,state,target,goal,ticks,rotor,protocol,*,mass):
        assert mass == .11 and ticks == 64 and state == prior["plan"]["reset"]
        assert target != prior["commissioning"]["movement"]["run"]["trace"][-1]["reference_q_rad"]
        run = prior["commissioning"]["movement"]["run"].copy()
        # Artificial aborted trial; original trace stays intact as a test double.
        run.update(checks=dict(run["checks"],completed=False),peak_requested_nm=4.)
        return run
    monkeypatch.setattr(trial.loaded.enc.route.drain.loaded.timed.prior.mass_plant,"movement",over_budget)
    r = trial.report()
    assert r["release"] is None and "hold" not in r["commissioning"]
    assert "requested_torque_nm" in r["commissioning"]["movement"]["failures"]
    assert all(v["status"]=="blocked_commissioning" for v in r["tasks"].values())
