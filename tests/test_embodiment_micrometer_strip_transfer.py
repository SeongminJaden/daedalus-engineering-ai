import copy
import json
import hashlib
import os
from pathlib import Path
import pytest
from projects.manipulator import embodiment_micrometer_strip_transfer as study


def test_fixture_registration_and_actual_executions():
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-micrometer-strip-transfer-v1.json"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == "1f9b8f59fd0fd283f8ba80b18273437631f9737c675c9b92a4347245ef7031f8"
    d = study.audit() if os.environ.get("MICROMETER_STRIP_REPLAY") == "1" else json.loads(archive.read_text())
    p = d["protocol"]
    assert d["protocol_sha256"] == study.io.digest(p)
    assert [tuple(c["xyz_mm"]) for c in p["cells"]] == list(study.PADS)
    assert p["selected_goal_m"] == next((c["goal_m"] for c in p["candidates"] if c["eligible"]),None)
    src = study.io.pinned(study.SOURCE)
    assert p["models"][1] == src["model"]["sha256"]
    count = 0
    for row,old in zip(d["rows"],src["route"],strict=True):
        state = {k:old["adapted"]["run"]["trace"][-1][k] for k in study.prior.bridge.reverse.forward.FIELDS}
        assert row["start"]["release_sha256"] == study.io.digest(state)
        seen = set()
        for m in row["methods"].values():
            if m["execution"] is None:
                assert m["physical_passed"] is None
                assert not m["action"] or m["action"]["command_m"] is None
                continue
            key = study.io.digest(dict(start=row["start"],command_m=m["action"]["command_m"],protocol_sha256=d["protocol_sha256"]))
            assert key == m["execution"]
            seen.add(key)
            w = row["executions"][key]
            assert w["assessment"]["goal_m"] == p["selected_goal_m"]
            assert m["physical_passed"] == w["assessment"]["passed"]
            if w["run"]:
                tr = w["run"]["trace"]
                assert study.io.digest(tr) == w["assessment"]["trace_sha256"]
                assert all(tr[0][k] == v for k,v in state.items())
        assert seen == set(row["executions"])
        count += sum(w["run"] is not None for w in row["executions"].values())
    assert d["unique_plant_runs"] == count == 2
    assert all(m["physical_passed"] is True for r in d["rows"] for m in r["methods"].values())
    assert all(r["methods"]["combined"]["execution"] == r["methods"]["isotropic"]["execution"] for r in d["rows"])


def test_failed_predecessor_rejected():
    src = study.io.pinned(study.SOURCE)
    old = study.io.pinned(study.prior.bridge.REVERSE)
    starts,*_ = study.strata.lattice.geometry_inputs()
    r = copy.deepcopy(src["route"][0])
    r["adapted"]["assessment"]["passed"] = False
    with pytest.raises(ValueError,match="achieved"):
        study.release(r,old["rows"][0],starts[0])
