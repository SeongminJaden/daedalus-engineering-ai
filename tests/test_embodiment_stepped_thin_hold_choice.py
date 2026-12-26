import copy
import json

import numpy as np
import pytest

from projects.manipulator import embodiment_stepped_thin_hold_choice as study


def test_regeneration():
    result = json.dumps(study.audit(), sort_keys=True, separators=(",", ":"), allow_nan=False)
    assert (result + "\n").encode() == study.ARCHIVE.read_bytes()


def test_original_state_and_deadline_witnesses():
    data = json.loads(study.ARCHIVE.read_bytes())
    parent = study.prior.source.radial.previous.pinned(study.prior.ARCHIVE, study.SOURCE_SHA)
    segments = [parent["hold"], *data["extra_segments"]]
    for index, (segment, candidate) in enumerate(zip(segments, data["candidates"], strict=True)):
        first = segment["trace"][0]
        if index:
            last = segments[index-1]["trace"][-1]
            assert all(first[key] == last[key] for key in ("q_rad", "qd_rad_s", "reference_q_rad"))
        assert all(r["reference_q_rad"] == first["reference_q_rad"] for r in segment["trace"])
        final = segment["trace"][-1]
        error = np.max(np.abs(np.subtract(final["q_rad"], final["reference_q_rad"])))
        assert error == candidate["joint_error_rad"]
        assert candidate["checks"]["terminal_joint"] == (error <= data["joint_endpoint_limit_rad"])
        assert candidate["elapsed_s"] == (64+sum(s["ticks"] for s in segments[:index+1]))/32
    assert [s["hold_ticks"] for s in data["candidates"]] == [16,32,64]
    assert all([k for k,v in s["checks"].items() if not v] == ["terminal_joint"] for s in data["candidates"])
    assert data["selected_ticks"] is data["release"] is None
    assert data["nominal"]["passed"]
    assert all(row["status"] == "blocked" and row["run"] is row["policy"] is None
               for row in [*data["approach"], data["mark"]])


def test_path_violation_persists_when_terminal_gates_recover():
    data = json.loads(study.ARCHIVE.read_bytes())
    first, last = copy.deepcopy(data["extra_segments"])
    last["checks"] = dict.fromkeys(last["checks"], True)
    first["checks"]["stock"] = False
    summary = study.summarize([first,last],64)
    assert not summary["passed"] and not summary["checks"]["stock"]
    assert summary["checks"]["terminal_joint"]
    del first["checks"]["stock"]
    with pytest.raises(ValueError,match="release checks"):
        study.summarize([first,last],64)
