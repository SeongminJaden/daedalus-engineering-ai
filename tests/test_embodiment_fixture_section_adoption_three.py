import json

from projects.manipulator import embodiment_fixture_section_adoption_three as s


def test_requested_schedule_and_fixed_plant(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda wall,**kw:(wall,kw))
    for reading in s.READINGS:
        assert s.simulate(reading)==(5.90,dict(controller_wall_mm=reading,velocity_phase=0.,support=1_805_602.5,adoption_updates=3))


def test_unchanged_controls_prefixes_and_four_way_comparison():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-three-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-adoption-two-v1.json",s.TWO_SHA)
    assert [r["indicated_mm"] for r in data["cases"]]==list(s.READINGS)
    for r,c in zip(data["cases"],old["cases"],strict=True):
        for key in ("one_update","two_updates","four_updates","four_update_rating"):
            assert r[key]==c[key]
        three=r["three_updates"]
        for key in ("one_update","two_updates"):
            assert three["prefix_sha256"]==r[key]["prefix_sha256"] and three["fit"]==r[key]["fit"]
        assert r["one_two_three_prefix_verified"] and not r["four_update_prefix_verified"]
        assert r["three_minus_four"]==s.difference(r["four_updates"],three)
        assert three["full_support_check"]["passes"]==(three["peaks"]["displacement_m"]["displacement_m"]<=1e-6)
