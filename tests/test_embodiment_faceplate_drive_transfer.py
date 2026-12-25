import json
import numpy as np
import pytest
from projects.manipulator import embodiment_faceplate_drive_transfer as study


def test_byte_regeneration_without_training_or_unsupported_motion(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("unexpected model fit or plant replay")
    monkeypatch.setattr(study.axis,"fit",forbidden)
    monkeypatch.setattr(study.axis.learned,"fit",forbidden)
    monkeypatch.setattr(study.rail.edge.prior.transfer,"replay",forbidden)
    result=study.audit()
    assert (json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()


def test_separate_releases_and_full_denominator():
    data=json.loads(study.ARCHIVE.read_bytes())
    assert data["goals_m"] == [[.448,.180,.025],[.456,.186,.027]]
    assert len({c["start_sha256"] for c in data["cases"].values()})==2
    assert data["lightest_eligible"] is None
    for case in data["cases"].values():
        assert case["mass_within_cap"] and case["observed_runs"]==0
        entry,suffix=case["legs"]
        assert study.source.digest(entry["start"])==case["start_sha256"]
        assert [entry["status"],suffix["status"]]==["abstained","blocked"]
        assert entry["outcome"]["ik"] is None and entry["outcome"]["run"] is None
        assert suffix["start"] is None and suffix["outcome"] is None


def test_domain_witness_and_reused_displacement_refusal():
    data=json.loads(study.ARCHIVE.read_bytes())
    model=json.loads(study.axis.ARCHIVE.read_bytes())["model"]
    facets=np.array(model["absolute_octant_facets"])
    for case in data["cases"].values():
        outcome=case["legs"][0]["outcome"]
        req=outcome["request"]
        delta=np.subtract(req["goal_xyz"],req["tool_xyz"])
        margin=max(facets[:,:3]@abs(delta)+facets[:,3])
        assert margin>model["boundary_guard_m"]
        assert outcome["decision"]["margin_m"]==pytest.approx(margin)
        with pytest.raises(ValueError,match="Overlapping"):
            study.axis.edge.reject_overlap(req["goal_xyz"],req["tool_xyz"],([], [delta.tolist()]))
