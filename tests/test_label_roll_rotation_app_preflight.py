from scripts.preflight_app_label_roll_rotation import audit


def test_preflight_keeps_geometry_cost_separate_from_animation():
    r = audit()
    assert r["source"]["payload"] == r["candidate"]["payload"]
    assert r["candidate"]["animation"]["additional_accessor_bytes"] > r["source"]["animation"]["additional_accessor_bytes"]
    assert not any(r[k] for k in ("host_approval_verified","device_eligibility_verified",
                                   "billing_verified","app_run","spending_authorized"))
