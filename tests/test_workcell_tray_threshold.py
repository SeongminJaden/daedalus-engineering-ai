import json

from scripts.workcell_tray_threshold import choose, study
from scripts.workcell_ring_center import ROOT


def test_only_training_contacts_control_the_choice():
    clean = [{"contacts":0} for _ in range(11)]
    held = [{"contacts":int(i>=7)} for i in range(11)]
    assert choose([clean]*3)==10
    assert choose([clean,clean,held])==6
    assert choose([[{"contacts":1}]*11])==0


def test_unseen_failure_and_valid_motion_tradeoff():
    data = study()
    assert data == json.loads((ROOT/"workcell-tray-threshold-400.json").read_bytes())
    for width,choices,accepted,hits in [(2048,[9,9,10,9],706,3),(4096,[10]*4,768,0)]:
        rows = [r for r in data["results"] if r["width_px"]==width]
        assert [r["selected"]["limit_um"] for r in rows] == choices
        assert sum(r["selected"]["rigid"] for r in rows)==accepted
        assert sum(r["selected"]["contacts"] for r in rows)==hits
        for row in rows:
            training=[r["grid"] for r in rows if r["held_tray"]!=row["held_tray"]]
            assert row["selected"] == row["grid"][choose(training)]
            assert row["grid"][9]["contacts"]==0
            assert row["grid"][9]["rigid"]<=row["grid"][10]["rigid"]
