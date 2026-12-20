import json
import pytest

from projects.manipulator import embodiment_fixture_section_adoption_two as s


def test_full_prefix_guard_and_truncated_unverified():
    row=dict(prefix_sha256="first",fit={"mass_kg":.55})
    assert s.verify(row,98,row)
    assert not s.verify(row,97,row)
    with pytest.raises(ValueError,match="prefixes"):
        s.verify(dict(row,prefix_sha256="different"),98,row)
    with pytest.raises(ValueError,match="fits"):
        s.verify(dict(row,fit={"mass_kg":.54}),98,row)


def test_verified_controls_and_three_schedules():
    d=json.loads((s.ref.ROOT/"embodiment-fixture-section-adoption-two-v1.json").read_bytes())
    old=s.ref.frozen("embodiment-fixture-section-adoption-v1.json",s.ADOPTION_SHA)
    assert [r["indicated_mm"] for r in d["cases"]]==list(s.READINGS)
    for r,o in zip(d["cases"],old["cases"],strict=True):
        one,two,four=(r[k] for k in ("one_update","two_updates","four_updates"))
        assert one==o["immediate"] and four==o["four_updates"]
        assert r["one_two_prefix_verified"] and not r["four_update_prefix_verified"]
        assert s.verify(two,98,one)
        assert two["fit"]["mass_kg"]==four["estimated_mass_kg"]
        assert r["two_minus_four"]==s.difference(four,two)
