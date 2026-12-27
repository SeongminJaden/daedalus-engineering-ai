import json
import os
from pathlib import Path
from projects.manipulator import embodiment_frame_route_length_paths as study


def test_mass_failure_and_missing_dynamics_are_distinct():
    assert study.status(1.21,1.2,True,None)=="ineligible"
    assert study.status(1.21,1.22,True,None)=="unknown"
    assert study.status(1.17,1.2,True,True)=="eligible"


def test_samples_share_boundaries_and_preserve_command_lineage():
    path=os.environ.get("FRAME_ROUTE_LENGTH_REPORT")
    d=json.loads(Path(path).read_text()) if path else study.audit()
    assert d["cases"]["nominal"]["observed_dynamic_pass"] is None
    assert d["cases"]["short"]["observed_traces"]==[r["trace_sha256"] for r in d["motions"]]
    for case in d["cases"].values():
        legs=case["legs"]
        for leg in legs:
            if leg["samples"]:
                assert len(leg["samples"])==9
                assert (leg["status"]=="passed")== (leg["goal_error_m"]<=.0001 and all(all(s["checks"].values()) for s in leg["samples"]))
        for a,b in zip(legs,legs[1:]):
            if a["samples"] and b["samples"]:
                assert a["samples"][-1]==b["samples"][0]
