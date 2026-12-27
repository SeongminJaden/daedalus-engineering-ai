import json
import os
from pathlib import Path
import numpy as np
from projects.manipulator import embodiment_frame_dowel_screen as study


def test_missing_mark_or_abstention_blocks_selection():
    c=dict(length_case="test",mass_kg=1.,marks=[dict(decisions={"radial":{"status":"static_pass"}})])
    assert study.choose([c],"radial") is None
    c["marks"].append(dict(decisions={"radial":{"status":"abstained"}}))
    assert study.choose([c],"radial") is None


def test_frame_roundtrip_and_gates_against_direct_ik():
    path=os.environ.get("FRAME_DOWEL_REPORT")
    d=json.loads(Path(path).read_text()) if path else study.audit()
    f=study.dowel.io.pinned(study.FIXTURE)
    rot,offset=study.adapter.frame(d["frame"])
    assert len(d["cases"])==2
    for case,old in zip(d["cases"],f["cases"],strict=True):
        for r,control in zip(case["marks"],old["rows"],strict=True):
            np.testing.assert_allclose(rot@(np.asarray(r["local_target_mm"])/1000)+offset,r["target_m"])
            for solution in r["assessments"].values():
                np.testing.assert_allclose(solution["command_m"],r["target_m"],atol=1e-12,rtol=0)
                assert solution["endpoint"]["checks"]==control["retargeted"]["checks"]
            assert len(r["assessments"])==1
