import pytest
from projects.manipulator import embodiment_ak70_bellows_transfer as study


def test_fixture_and_zero_trial_abstention(monkeypatch):
    assert study.fixture()["goal_m"]==[.420,.080,.085]
    with pytest.raises(ValueError,match="selection"):
        study.execute([dict(body=dict(choice=None)),dict(body=dict(choice=None))])
    calls=[]
    def excluded(receipts):
        calls.append([r["body"]["choice"] for r in receipts])
        return dict(status="excluded",run=None)
    monkeypatch.setattr(study,"execute",excluded)
    result=study.report()
    assert calls==[["ak70",None]]
    assert [(s["status"],s["trace_sha256"]) for s in result["scores"]]==[("excluded",None),("abstained_on_encoder",None)]


def test_admission_failure_blocks_policy_and_plant(monkeypatch):
    def withheld(*args):
        return dict(admitted=True,historical_goal_gap_m=.019)
    def forbidden(*args,**kwargs):
        pytest.fail("Excluded request reached policy or dynamics")
    monkeypatch.setattr(study.enc.cube.pan.fixture.prior.s,"admission",withheld)
    monkeypatch.setattr(study.enc.cube.adapter,"predict",forbidden)
    monkeypatch.setattr(study.enc.route.drain.loaded.timed.prior.mass_plant,"movement",forbidden)
    # Freezing the development choices reads only archives.
    report=study.report()
    assert report["experiment"]["status"]=="excluded" and report["experiment"]["run"] is None
