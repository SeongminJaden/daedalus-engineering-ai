import json
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_frame_dowel_sequence as study


@pytest.fixture(scope="module")
def doc():
    p=os.environ.get("FRAME_DOWEL_SEQUENCE_REPORT")
    return json.loads(Path(p).read_text()) if p else study.audit()


def test_handoff_and_shared_execution(doc):
    for method in ("radial","hull"):
        state=doc["initial_release"]
        for row in doc["legs"]:
            d=row["decisions"][method]
            if state is None:
                assert d["status"]=="blocked_predecessor" and d["execution"] is None
            if d["execution"]:
                w=row["executions"][d["execution"]]
                assert w["start"]==state and w["command_m"]==d["command_m"]
                state=w["outcome"]["handoff"]
                if state:
                    assert study.io.digest(w["run"]["trace"])==w["run"]["trace_sha256"]
                    assert all(w["run"]["trace"][-1][k]==v for k,v in state.items())
            else:
                state=None
        assert doc["completed"][method]==(state is not None)


def test_registered_gates_and_clock(doc):
    for row in doc["legs"]:
        assert set(row["executions"])=={d["execution"] for d in row["decisions"].values() if d["execution"]}
        for w in row["executions"].values():
            if w["outcome"]["handoff"]:
                assert all(w["run"]["checks"].values())
                assert w["run"]["trace"][-1]["tick"]==16
                assert all(v>=0 for v in w["outcome"]["budget_margins"].values())
