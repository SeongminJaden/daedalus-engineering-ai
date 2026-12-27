import pytest
from projects.manipulator import embodiment_frame_carton_replay as study


def test_changed_terminal_reference_refused():
    route = study.fixture.prior
    prefix,ceramic,donor,carton = map(study.io.pinned,(route.previous.PREFIX,route.SOURCE,
        study.seq.prior.replay.source.NOMINAL,study.curriculum.audit.CARTON))
    witness = next(iter(ceramic["runs"].values()))
    witness["end"]["reference_q_rad"][0] += .001
    with pytest.raises(ValueError,match="handoff"):
        study.qualified_start(prefix,ceramic,donor,carton["registration"])


def test_exact_movement_arguments_at_simulator_boundary(monkeypatch):
    adapted = study.io.pinned(study.ADAPTED)
    target = adapted["rows"]["short"]["adapted"]["radial"]["endpoint"]["ik"]["retarget_q_rad"]
    carton = study.io.pinned(study.curriculum.audit.CARTON)["registration"]
    class VerifiedInvocation(Exception):
        pass
    def inspect(arm,stock,state,q,goal,ticks,inertia,prep):
        assert q == target and goal == carton["geometry"]["goal_m"] and ticks == 24
        assert study.io.digest(state) == carton["short_state_sha256"]
        assert set(state) == {"q_rad","qd_rad_s","reference_q_rad"}
        raise VerifiedInvocation
    monkeypatch.setattr(study.seq.selection.timing,"movement",inspect)
    with pytest.raises(VerifiedInvocation):
        study.report()
