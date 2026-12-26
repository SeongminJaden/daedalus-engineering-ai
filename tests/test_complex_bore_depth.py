from scripts.compare_complex_bore_depth import control


def test_taper_is_hidden_at_middle_but_detected_near_end():
    d=control()
    assert d["unresolved_planes"]==0 and d["changed_decisions"]>0
    rows={p["fraction"]:p for p in d["target_planes"]}
    assert rows[.5]["maximum_absolute_delta_um"] < .1
    assert rows[.9]["maximum_absolute_delta_um"] > 3
    assert rows[.1]["maximum_absolute_delta_um"] > 3
