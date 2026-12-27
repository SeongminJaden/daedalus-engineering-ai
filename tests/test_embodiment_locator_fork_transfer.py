import json
import os
from pathlib import Path
from projects.manipulator import embodiment_locator_fork_transfer as study


def test_authored_mark_and_clock():
    assert study.GOAL==[.405,.248,.137]
    assert study.clock.TICKS==72


def test_registered_single_trial():
    path=os.environ.get("LOCATOR_FORK_REPORT")
    d=json.loads(Path(path).read_text()) if path else study.audit()
    p=d["registration"]
    assert study.io.digest(p)==d["registration_sha256"]
    prev=study.io.pinned(study.SOURCE)["run"]
    state={k:prev["trace"][-1][k] for k in ("q_rad","qd_rad_s","reference_q_rad")}
    assert p["start"]["release_sha256"]==study.io.digest(state) and p["predecessor"]==prev["trace_sha256"]
    if not all(p["checks"].values()):
        assert d["status"]=="geometry_excluded" and d["action"] is None
    if d["run"] is None:
        assert d["passed"] is None and d["status"]!="passed"
    else:
        assert d["forecast"]["allow"]
        assert study.io.digest(d["run"]["trace"])==d["run"]["trace_sha256"]
        assert all(d["run"]["trace"][0][k]==v for k,v in state.items())
        if d["passed"]:
            assert all(d["run"]["checks"].values()) and d["run"]["peak_requested_nm"]<=3.58
            assert d["run"]["stress_pa"]<=91500
