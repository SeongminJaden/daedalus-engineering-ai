from copy import deepcopy
import hashlib
import pytest
from projects.manipulator import embodiment_reed_horizon_choice as study


def test_scopes_and_stress_tradeoff():
    d=study.audit()
    assert hashlib.sha256(study.dataset.prior.encoded(d).encode()).hexdigest()=="21a57dea6ea8be9a753d3cfb04a4231fa78e0868be121c21014e00ef2f3b4444"
    first=d["scenarios"]["first_mark"]
    assert first["registered_stress"]["feasible_frontier"]==["4.0","4.1"]
    assert first["registered_stress"]["mass_first_choice"]=="4.0"
    assert first["illustrative_91kpa"]["mass_first_choice"]=="4.1"
    a,b=first["registered_stress"]["scores"].values()
    assert a["measured"]["mass_kg"]<b["measured"]["mass_kg"]
    assert a["measured"]["requested_nm"]<b["measured"]["requested_nm"]
    assert a["measured"]["stress_pa"]>b["measured"]["stress_pa"]


def test_missing_suffix_and_known_prefix_violation():
    full=study.audit()["scenarios"]["requested_route"]
    base=full["registered_stress"]
    assert base["mass_first_choice"] is None
    for score in base["scores"].values():
        assert score["status"]=="unknown"
        assert score["missing"]==["mark_2/excluded"] and score["complete_elapsed_s"] is None
        assert score["measured"]["observed_s"]==3.
    tighter=full["illustrative_91kpa"]
    assert tighter["scores"]["4.0"]["status"]=="ineligible"
    assert "stress_pa" in tighter["scores"]["4.0"]["failures"]
    assert tighter["scores"]["4.1"]["status"]=="unknown"


def test_swapped_state_and_fabricated_suffix_refused():
    data={w:study.dataset.pinned(study.dataset.ROOT/n,h) for w,(n,h) in study.PINS.items()}
    swapped=deepcopy(data)
    swapped["4.0"]["legs"][0]["start"]=data["4.1"]["release"]
    with pytest.raises(ValueError,match="handoff"):
        study.bind(swapped)
    data["4.0"]["legs"][1]["policy"]={"status":"issued"}
    with pytest.raises(ValueError,match="Unexecuted"):
        study.bind(data)
