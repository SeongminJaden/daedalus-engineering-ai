import json
import math
import pytest
from projects.manipulator import embodiment_radial_vertical_preflight as study


def test_regeneration_and_support_geometry():
    report = study.audit()
    assert (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert len({r["task"]["trajectory_group_id"] for r in report["rows"]})==2
    assert len({r["task"]["lineage"] for r in report["rows"]})==1
    for r in report["rows"]:
        distance=math.dist(r["reference_start"]["xyz"],r["entry"]["xyz"])
        assert distance==pytest.approx(.05)
        assert r["decision"]["signed_radial_distance_m"]==pytest.approx(distance-report["support_m"][1])
        assert r["assumed_start_ball"]["minimum_interval_gap_m"]==pytest.approx(distance-.001-report["support_m"][1])
        assert r["decision"]["command_m"] is None and r["tracking_error_m"] is None
        assert r["successors"][0]["decision"] is None and r["successors"][0]["status"]=="blocked_on_abstention"


def test_uncertainty_touching_either_edge_is_inconclusive():
    for radius in (1.,5.):
        assert not study.radius_bounds(radius,1.,[2.,4.])["outside_for_all_starts"]
    assert study.radius_bounds(.5,.5,[2.,4.])["minimum_interval_gap_m"]==1.
    with pytest.raises(ValueError):
        study.radius_bounds(5.,-1.,[2.,4.])


def test_split_overlap_refused(monkeypatch):
    pin=study.radial.previous.pinned
    def changed(path, sha):
        doc=pin(path,sha)
        if path==study.selection.ARCHIVE:
            doc["task_groups"][0]["family"]="vertical_approach"
        return doc
    monkeypatch.setattr(study.radial.previous,"pinned",changed)
    with pytest.raises(ValueError,match="split overlap"):
        study.audit()
