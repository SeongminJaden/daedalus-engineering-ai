import json
import math

import numpy as np

from scripts.workcell_heading_recovery import peak_step, recover, study, travel


def test_discrete_maximum_including_plateau_and_endpoints():
    for a in ([2], [1, 2, 2, 1], [4, 3, 2], [0, 1, 2]):
        assert peak_step(len(a)-1, a.__getitem__) == a.index(max(a))


def test_recovery_against_exhaustive_square():
    normals = np.vstack([np.eye(2), -np.eye(2)])
    support = np.full(4, travel.RADIUS + 1.2e-6)
    offset = np.array([.6e-6, .8e-6])
    bound = math.radians(5)
    best, slack, upper = recover(offset, normals, support, bound)
    angles = np.linspace(-bound, bound, 101)
    unit = -offset / np.linalg.norm(offset)
    directions = np.outer(np.cos(angles), unit) + np.outer(np.sin(angles), [-unit[1],unit[0]])
    points = offset + np.arange(101)[:,None,None] * travel.STEP_UM*1e-6 * directions
    scores = (support - travel.RADIUS - points @ normals.T).min(axis=(1,2))*1e6 - travel.ERROR_UM
    assert best == scores.argmax()
    assert abs(slack - max(scores)) < 1e-9 and upper >= slack


def test_replay_failure_roster():
    result = study()
    assert result == json.loads((travel.ROOT / "workcell-heading-recovery-400.json").read_bytes())
    blocked = [r for r in result["rows"] if r["status"] == "infeasible"]
    assert len(result["rows"]) == 17 and len(blocked) == 4
    assert all(r["bound_deg"] == 5 and r["continuous_upper_um"] < 0 for r in blocked)
    for row in result["rows"]:
        assert (row["first_contact_mm"] is None) == (row["status"] == "recovered")
