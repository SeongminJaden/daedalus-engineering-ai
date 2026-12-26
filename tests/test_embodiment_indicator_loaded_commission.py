import json
import os
from pathlib import Path
import sys

import numpy as np
import pytest


@pytest.fixture(scope="module")
def study():
    limit=sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(max(limit,3500))
        from projects.manipulator import embodiment_indicator_loaded_commission
    finally:
        sys.setrecursionlimit(limit)
    return embodiment_indicator_loaded_commission


@pytest.fixture(scope="module")
def report(study):
    path=os.getenv("INDICATOR_COMMISSION_REPORT")
    return json.loads(Path(path).read_bytes()) if path else study.audit()


def test_initial_gravity_torque_matches_150g_only(study,report):
    initial=report["phases"]["movement"]["run"]["trace"][0]
    bc,geo=study.sim.source.radial.bc,study.sim.source.transfer.wall
    arm=geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),(40,80,3.66))
    q=np.array(initial["q_rad"])
    rest=np.zeros_like(q)
    torque=study.commissioning.loaded.payload.torque
    true=torque(arm,q,rest,rest,.150)
    assert np.allclose(initial["command"]["requested_nm"],true,rtol=0,atol=1e-10)
    assert np.max(np.abs(true-torque(arm,q,rest,rest,.125)))>.001


def test_release_and_task_are_conditional(study,report):
    parent=study.io.pinned(study.indicator.station.sequence.RELEASE)
    state={k:parent["phases"]["movement"]["trace"][0][k] for k in study.source.base.STATE}
    for name in ("movement","hold"):
        entry=report["phases"][name]
        if state is None:
            assert entry is None
            continue
        r=entry["run"]
        assert study.io.digest(r["trace"])==r["trace_sha256"]
        assert all(r["trace"][0][k]==v for k,v in state.items())
        gates=list(study.source.parent.commissioning.MOTION_GATES)
        if name=="hold":
            gates+=["terminal_joint","terminal_speed","tracking"]
        passed=(all(r["checks"][k] for k in gates) and r["peak_requested_nm"]<=report["caps"]["requested_torque_nm"]
                and r["stress_pa"]<=report["caps"]["stress_pa"] and report["identity"]["mass_kg"]<=report["caps"]["mass_kg"])
        assert entry["released"]==passed and bool(entry["failures"])!=passed
        state={k:r["trace"][-1][k] for k in study.source.base.STATE} if passed else None
    assert report["release"]==state
    leg=report["task"]
    if state is None:
        assert leg==study.attempt(None,None,None,None,None,None)
    else:
        assert leg["release_sha256"]==study.io.digest(state)
        if leg["run"] is None:
            assert leg["assessment"]["passed"] is None and leg["assessment"]["metrics"] is None
        else:
            assert leg["forecast"]["allow"] and leg["run"]["ticks"]==48
            assert all(leg["run"]["trace"][0][k]==v for k,v in state.items())
    assert report["load_step_control"]==study.io.pinned(study.CONTROL)["assessment"]
