from scripts import preflight_app_label_roll_texture as study


def test_texture_variant_keeps_geometry_and_counts_separate():
    result = study.report()
    assert result["spool_triangles_identical"] and result["animation_declarations_identical"]
    assert result["plain"]["limits"]["triangles"] == result["textured"]["limits"]["triangles"] == 505338
    assert result["delta"]["rgba8_full_mip_bytes"] == 174764
    assert result["delta"]["packed_accessor_bytes"] == 276480
    assert result["delta"]["hypothetical_payload_bytes"] == (
        result["delta"]["packed_accessor_bytes"]+result["delta"]["rgba8_full_mip_bytes"])
    assert result["plain"]["animation"] == result["textured"]["animation"]
    assert not result["device_eligibility_verified"] and not result["billing_verified"]
