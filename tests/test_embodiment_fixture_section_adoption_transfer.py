import json
from projects.manipulator import embodiment_fixture_section_adoption_transfer as s


def test_rigid_transfer_settings(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda wall,**kw:(wall,kw))
    for reading in s.READINGS:
        assert s.simulate(reading)==(5.90,dict(controller_wall_mm=reading,velocity_phase=.5,
                                               support=1_823_289.3,adoption_updates=3,task_id="panel_rows-02"))


def test_control_history_and_support_checked_separately():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-transfer-v1.json").read_bytes())
    prior=s.ref.frozen("embodiment-fixture-section-station-matched-v1.json",s.MATCHED_SHA)
    assert d["archived_four_effective_stiffness_nm_rad"]==1_805_602.5
    assert [r["indicated_mm"] for r in d["cases"]]==list(s.READINGS)
    for c in d["cases"]:
        four,=(r["station02"] for r in prior["cases"] if (r["indicated_mm"],r["velocity_phase"])==(c["indicated_mm"],.5))
        three=c["three_updates"]
        assert four==c["four_updates"] and c["same_prefix_and_fit_verified"]
        assert three["prefix_sha256"]==four["prefix_sha256"] and three["run"]["fit"]==four["fit"]
        assert three["rating"]["passes"]==(three["peaks"]["displacement_m"]["displacement_m"]<=d["budget_m"])
