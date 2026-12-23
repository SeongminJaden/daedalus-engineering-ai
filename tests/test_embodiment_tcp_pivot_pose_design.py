import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from projects.manipulator import embodiment_tcp_pivot_pose_design as design

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-tcp-pivot-pose-design-v1.json"


def test_reproduction_and_finite_pool_choice():
    report = design.study()
    assert ARCHIVE.read_bytes() == (json.dumps(report,indent=2,allow_nan=False)+"\n").encode()
    selection = report["result"]["selection"]
    assert len(selection["triples"]) == 35
    assert len(selection["tied_ids"]) == 8 and selection["selected_ids"] == [1,2,5]
    ev = report["result"]["evaluations"]
    assert ev["selected"]["clean_fit"]["condition_number"] < ev["baseline"]["clean_fit"]["condition_number"]
    for e in ev.values():
        candidate = next(t for t in selection["triples"] if t["ids"] == e["ids"])
        np.testing.assert_allclose(candidate["smallest_singular_value"],e["clean_fit"]["singular_values"][-1])


def test_holdout_does_not_change_selection_or_clean_or_noisy_fits():
    report = json.loads(ARCHIVE.read_bytes())
    pool = [r["base_from_flange"] for r in report["fit_candidates"]]
    held = np.eye(4)
    held[:3,:3] = Rotation.from_rotvec([1.,2.,-1.]).as_matrix()
    held[:3,3] = [.2,-.6,.5]
    changed = design.experiment(pool,held,[.02,0,0],[0.,0.,0.])
    reference = report["result"]
    assert changed["selection"] == reference["selection"]
    for name in ("selected","baseline"):
        before, after = reference["evaluations"][name],changed["evaluations"][name]
        assert before["clean_fit"] == after["clean_fit"]
        for a,b in zip(before["trials"],after["trials"],strict=True):
            assert a["fit"] == b["fit"] and a["fit_observations_sha256"] == b["fit_observations_sha256"]
            assert a["verification_pose_sha256"] != b["verification_pose_sha256"]


def test_no_eligible_triple_is_preserved():
    result = design.select([np.eye(4),np.eye(4),np.eye(4),None])
    assert result["selected_ids"] is None and result["tied_ids"] == []
    assert [r["status"] for r in result["triples"]] == ["unobservable"] + ["unavailable_ik"]*3
