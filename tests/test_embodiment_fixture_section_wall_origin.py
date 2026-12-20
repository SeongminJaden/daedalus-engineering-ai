import json

from projects.manipulator import embodiment_fixture_section_wall_origin as s


def test_full_stiffness_range_and_direct_endpoint():
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-origin-v1.json").read_bytes())
    assert data["stiffness_after_loss_nm_rad"]==1_805_602.5
    assert [r["indicated_mm"] for r in data["cases"]]==[5.88,5.90]
    for pair in data["cases"]:
        for phase in ("zero","half"):
            case=pair[phase]
            lo,hi=case["stiffness_interval_nm_rad"]
            verdict=lo<=s.EFFECTIVE and (hi is None or hi>=s.NOMINAL)
            assert pair["ratings"][phase]["passes"]==verdict
        measured=pair["zero"]["metrics"]["peaks"]["displacement_m"]["displacement_m"]
        assert pair["ratings"]["zero"]["passes"]==(measured<=data["budget_m"])
        assert pair["zero"]["metrics"]["sample_count"]==768


def test_half_controls_reused_verbatim():
    archive=s.ref.frozen("embodiment-fixture-section-wall-pair-v1.json",s.SOURCE)
    data=json.loads((s.ref.ROOT/"embodiment-fixture-section-wall-origin-v1.json").read_bytes())
    for pair in data["cases"]:
        assert pair["half"] in archive["cases"]
        assert pair["zero"]["dimensions_mm"]==pair["half"]["dimensions_mm"]==[80,100,5.9]
        assert pair["zero"]["mass_kg"]==pair["half"]["mass_kg"]
