import json
import math
import os
from pathlib import Path
import pytest
@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_light_guide_aspect
    return embodiment_light_guide_aspect


def test_commissioning_gate_separates_handoff_from_advisory_checks(study):
    source = study.io.pinned(study.prior.previous.COMMISSION)
    control = study.io.pinned(study.CONTROL)
    phase = source["hold"]
    gates = (*study.commissioning.MOTION_GATES, "terminal_joint", "terminal_speed", "tracking")
    passed = study.phase_handoff(phase, gates, control["caps"], source["mass_kg"])
    assert passed == source["release"]
    assert study.phase_handoff(phase, gates, dict(control["caps"], requested_torque_nm=1), source["mass_kg"]) is None
    phase["trace"][-1]["qd_rad_s"][1] += .01
    with pytest.raises(ValueError, match="Invalid phase trace"):
        study.phase_handoff(phase, gates, control["caps"], source["mass_kg"])


def test_independent_commissioning_and_gated_task(study):
    path = os.getenv("LIGHT_GUIDE_ASPECT_REPORT")
    data = json.loads(Path(path).read_text()) if path else study.audit()
    assert data["sources"][study.CONTROL[0]] == study.CONTROL[1]
    width, height, wall = study.SECTION
    area = width*height - (width-2*wall)*(height-2*wall)
    beam = data["properties"]["beam"]
    assert math.isclose(beam["mass_kg"], area * 1e-6 * beam["length_m"] * 2700)
    assert data["identity"]["mass_kg"] < study.io.pinned(study.CONTROL)["identity"]["mass_kg"]
    assert data["deadlines_s"] == [.5, 1.]
    previous = None
    for name in ("movement", "hold"):
        phase = data["commissioning"][name]
        if phase is None:
            continue
        trace = phase["trace"]
        if previous is not None:
            assert all(trace[0][k] == previous[k] for k in study.base.STATE)
        previous = trace[-1]
    state = data["release"]
    for leg in data["legs"]:
        if state is None:
            assert leg["status"] == "blocked" and leg["run"] is None
            continue
        assert leg["start"] == state
        if leg["run"]:
            run = leg["run"]
            assert all(run["trace"][0][k] == state[k] for k in study.base.STATE)
            assert run["trace_sha256"] == study.io.digest(run["trace"])
        state = leg["result"]["handoff"] if leg["result"] else None
    assert data["route_passed"] == (state is not None)
    assert data["release"] == {k: previous[k] for k in study.base.STATE}
    entry, witness = data["legs"]
    assert entry["status"] == "failed" and witness["status"] == "blocked"
    assert entry["result"]["budget_margins"]["stress_pa"] == pytest.approx(-3588.19734, abs=.01)
    assert entry["run"]["peak_requested_nm"] < data["caps"]["requested_torque_nm"]
