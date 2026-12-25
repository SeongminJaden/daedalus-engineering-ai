import json
import pytest

from projects.manipulator import embodiment_commissioned_drive_panel as study


def test_coverage_requires_every_site():
    yes = dict(status="eligible",task_status="passed",combined_mass_kg=1.,peak_shoulder_nm=2.,task_error_m=.001)
    no = dict(status="ineligible",task_status="abstained",task_error_m=None)
    unknown = study.grouped({"left":yes}, ["left","right"])
    assert unknown["status"]=="unknown" and unknown["unassessed"]==["right"] and unknown["task_error_m"] is None
    failed = study.grouped({"left":yes,"offset":no}, ["left","right","offset"])
    assert failed["passes"]==1 and failed["denominator"]==3 and failed["failed"]==["offset"]
    assert failed["status"]=="ineligible" and failed["peak_shoulder_nm"] is None
    with pytest.raises(ValueError):
        study.grouped({},["left","left"])


def test_canonical_regeneration_and_release_pairing():
    report = study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert report["sites"]=={"left":[.45,.158,.019],"right":[.451,.205,.021],"offset":[.458,.200,.024]}
    for part,case in report["cases"].items():
        assert set(case["sites"])==set(report["sites"])
        for name,task in case["sites"].items():
            assert task["request"]["goal_xyz"]==report["sites"][name]
            if task["decision"]["command_m"] is None:
                assert task["status"]=="abstained" and task["ik"] is task["run"] is None
            if task["run"] is not None:
                run = task["run"]
                assert all(run["trace"][0][k]==case["start"][k] for k in study.prior.commission.STATE)
                assert run["passed"] == all(run["checks"].values())
        for group,sites in study.GROUPS.items():
            decision = report["decisions"][group]["rows"][part]
            assert decision["denominator"] == len(sites)
            assert decision["passes"] == sum(case["site_summaries"][k]["status"]=="eligible" for k in sites)
