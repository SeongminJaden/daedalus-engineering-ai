import json

from projects.manipulator import embodiment_fixture_second_hold as study
from projects.manipulator.embodiment_fixture_wrench import ROOT, frozen


def test_threshold_boundaries_and_exits_before_confirmation():
    rows=[dict(tick=i,time_s=i/48,position_norm_m=p,speed_m_s=v) for i,p,v in
          [(96,.0005,.001),(97,.00051,.001),(98,0.,0.),(99,0.,.0011),(100,.0006,.002)]]
    history=study.threshold_history(rows)
    assert history["observed_exits_s"]==[97/48,99/48]
    assert [x["limits"] for x in history["failing_samples"]]==[["position"],["speed"],["position","speed"]]
    assert study.threshold_history([rows[0],rows[-1]])["observed_exits_s"]==[]


def test_archive_matches_exact_transfer_and_scores():
    report=json.loads((ROOT/"embodiment-fixture-second-hold-v1.json").read_bytes())
    prior=frozen("embodiment-fixture-second-phase-v1.json",study.SECOND_SHA)
    for key,row in zip(("zero","half"),report["cases"],strict=True):
        study.verify_transfer(prior[key],row)
        assert row["updates"]==384
        assert [x["tick"] for x in row["hold_samples"]]==list(range(96,193))
        assert study.dwell(row["hold_samples"])==row["criterion"]
        assert study.threshold_history(row["hold_samples"])["observed_exits_s"]==row["observed_exits_s"]
