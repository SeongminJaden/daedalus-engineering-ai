import json
from projects.manipulator import embodiment_fixture_section_adoption as s


def test_only_two_immediate_cases(monkeypatch):
    monkeypatch.setattr(s,"measure",lambda actual,**kw:(actual,kw))
    for reading in s.READINGS:
        actual,args=s.immediate(reading)
        assert actual==5.90 and args==dict(controller_wall_mm=reading,velocity_phase=0.,
                                          support=1_805_602.5,adoption_updates=1)


def test_archived_fits_without_unwarranted_prefix_claim():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-station-matched-v1.json",s.MATCHED_SHA)
    assert [c["indicated_mm"] for c in d["cases"]]==list(s.READINGS)
    for row in d["cases"]:
        prior,=(c for c in old["cases"] if (c["indicated_mm"],c["velocity_phase"])==(row["indicated_mm"],0.))
        assert row["four_updates"]==prior["station01"]
        assert row["estimate_equality_verified"] and not row["preupdate_prefix_equality_verified"]
        assert row["immediate"]["fit"]["mass_kg"]==row["four_updates"]["estimated_mass_kg"]
        assert row["immediate_minus_four"]==s.difference(row["four_updates"],row["immediate"])


def test_immediate_tracking_gain_crosses_structural_limit():
    report=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-v1.json").read_bytes())
    for row in report["cases"]:
        one,four=row["immediate"],row["four_updates"]
        assert one["transfer_rms_m"]<four["transfer_rms_m"]
        assert four["peaks"]["displacement_m"]["displacement_m"]<=1e-6<one["peaks"]["displacement_m"]["displacement_m"]
        assert row["four_update_rating"]["passes"] and not one["full_support_check"]["passes"]
        assert row["immediate_minus_four"]["first_confirmed_s"]==0
