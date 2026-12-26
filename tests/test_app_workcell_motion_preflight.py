import pytest

from scripts.preflight_app_workcell_motion import animation_bytes, audit, measure


def test_animation_accessor_deduplication():
    doc = dict(meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])],
               animations=[dict(samplers=[dict(input=2, output=3), dict(input=2, output=3)])],
               accessors=[{}, {}, dict(count=5, componentType=5126, type="SCALAR"),
                          dict(count=5, componentType=5126, type="VEC3")])
    assert animation_bytes(doc) == dict(unique_animation_accessors=2, additional_accessor_bytes=80)
    doc["animations"][0]["samplers"][0]["input"] = 0
    assert animation_bytes(doc)["additional_accessor_bytes"] == 80


def test_pinned_motion_and_no_authorization():
    r = audit()
    assert r["static_geometry_preserved"]
    assert r["motion"]["animation"]["additional_accessor_bytes"] == 140
    assert r["static"]["animation"]["additional_accessor_bytes"] == 0
    assert r["motion"]["payload"]["input_limits"]["below_reference_limits"]
    assert not any(r[k] for k in ("host_approval_verified", "device_eligibility_verified", "billing_verified",
                                  "spending_authorized", "app_run"))
    with pytest.raises(ValueError, match="Changed"):
        measure(b"bad", r["motion"]["sha256"])
