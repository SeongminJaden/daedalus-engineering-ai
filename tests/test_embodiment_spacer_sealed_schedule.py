import copy
import json
import pytest
from projects.manipulator import embodiment_spacer_sealed_schedule as study


def test_regeneration_and_split_access(monkeypatch):
    load=study.paired.load
    read=[]
    def only_train(name):
        assert name in study.split.TRAIN
        read.append(name)
        return load(name)
    with monkeypatch.context() as m:
        m.setattr(study.paired,"load",only_train)
        m.setattr(study,"test_records",lambda *_: pytest.fail("Evaluation opened during selection"))
        seal=study.freeze()
    assert tuple(read)==study.split.TRAIN
    with monkeypatch.context() as m:
        m.setattr(study.split,"freeze",lambda: pytest.fail("Reselection during evaluation"))
        result=study.score(seal)
    text=json.dumps(dict(schema="daedalus.spacer_sealed_schedule.v1",development=seal,evaluation=result),
                    sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert text.encode()==study.ARCHIVE.read_bytes()


def test_unknown_times_cannot_win_or_undo_abstention():
    d=json.loads(study.ARCHIVE.read_bytes())
    for name,c in d["development"]["body"]["contexts"].items():
        for wall in c["scores"].values():
            assert all(wall[str(t)]["status"]!="feasible" and wall[str(t)]["missing"] for t in (12,20))
        assert c["choice"] is None or c["choice"]["ticks"]==16
    torque=d["evaluation"]["outcomes"]["torque_reserve"]
    assert torque["choice"] is None and torque["missed_feasible_choice"]
    assert torque["route_time_regret_s"] is None and torque["retrospective_oracle"]==dict(wall="3.9",ticks=16)
    assert all(s["12"]["status"]=="failed" for s in torque["scores"].values())


def test_retrospective_regrets_and_tamper():
    d=json.loads(study.ARCHIVE.read_bytes())
    assert d["evaluation"]["outcomes"]["registered"]["route_time_regret_s"]==.25
    structural=d["evaluation"]["outcomes"]["structural_88kpa"]
    assert structural["route_time_regret_s"]==0 and structural["mass_difference_kg"]==pytest.approx(.008184829846)
    seal=copy.deepcopy(d["development"])
    seal["body"]["contexts"]["registered"]["choice"]["ticks"]=12
    with pytest.raises(ValueError,match="seal"):
        study.score(seal)
