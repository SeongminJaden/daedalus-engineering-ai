import copy
import json
import pytest
from projects.manipulator import embodiment_stepped_spacer_sealed_choice as study


def test_regeneration_and_disjoint_access(monkeypatch):
    read=study.paired.load
    seen=[]
    def only_train(name):
        assert name in study.TRAIN
        seen.append(name)
        return read(name)
    monkeypatch.setattr(study.paired,"load",only_train)
    seal=study.freeze()
    assert tuple(seen)==study.TRAIN
    def only_test(name):
        assert name in study.TEST
        return read(name)
    monkeypatch.setattr(study.paired,"load",only_test)
    result=study.evaluate(seal)
    reference=json.loads(study.ARCHIVE.read_bytes())
    encoded=json.dumps(dict(schema=reference["schema"],development=seal,evaluation=result),
                       sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert encoded.encode()==study.ARCHIVE.read_bytes()


def test_refuse_tampered_choices_and_handoffs(monkeypatch):
    seal=study.freeze()
    tampered=copy.deepcopy(seal)
    tampered["receipt"]["choices"]["registered"]["choice"]="4.0"
    with pytest.raises(ValueError,match="decision"):
        study.evaluate(tampered)
    read=study.paired.load
    def altered(name):
        raw=read(name)
        if name=="spacer-grid-protocol":
            raw["outcomes"]["3.9"]["release"]["q_rad"][0]+=.01
        return raw
    monkeypatch.setattr(study.paired,"load",altered)
    with pytest.raises(ValueError,match="release"):
        study.evaluate(seal)


def test_regret_censoring_and_fixed_abstentions():
    data=json.loads(study.ARCHIVE.read_bytes())
    test=data["evaluation"]
    structural=test["comparison"]["structural_88kpa"]
    masses={w:c["mass_kg"] for w,c in test["candidates"].items()}
    assert structural["frozen_choice"]=="4.0" and structural["oracle_choice"]=="3.9"
    assert structural["feasible_mass_regret_kg"]==masses["4.0"]-masses["3.9"]
    torque=test["comparison"]["torque_reserve"]
    assert torque["comparison"]=="missed_feasible_option" and torque["frozen_choice"] is torque["feasible_mass_regret_kg"] is None
    assert len(test["unexecuted_pairs"])==55 and all(r["physical"] is None for r in test["unexecuted_pairs"])
    assert all([r["status"] for r in rows]==["excluded","blocked"] for rows in test["saddle"].values())
