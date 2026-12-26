from copy import deepcopy
import hashlib
import pytest
from projects.manipulator import embodiment_key_tray_schedule_frontier as study


def sources():
    d=study.data.dataset.pinned(study.data.dataset.ROOT/"embodiment-key-tray-dataset-v1.json",study.BASE_SHA)
    s={w:study.data.dataset.pinned(study.data.dataset.ROOT/n,h) for w,(n,h) in study.SLOW.items()}
    return d,s


def test_paired_full_route_choices():
    d=study.audit()
    assert hashlib.sha256(study.data.dataset.prior.encoded(d).encode()).hexdigest()=="ac261c2612f120d73de206e8a4c3eaeaa9cb876eda209890fb41abd6fca33e34"
    full=d["scenarios"]["exploratory_full_route"]
    assert full["original_deadline"]["frontier"]==["4.1/16"]
    relaxed=full["revised_deadline"]
    assert relaxed["frontier"]==["4.0/20","4.1/16","4.1/20"]
    assert relaxed["fastest"]=="4.1/16" and relaxed["lightest"]=="4.0/20"
    assert full["torque_reserve"]["frontier"]==["4.0/20"]
    assert full["stress_reserve"]["frontier"]==["4.1/20"]
    assert full["both_reserves"]["fastest"] is None


def test_missing_suffix_never_used_even_with_relaxed_caps():
    a,b=sources()
    records=study.bind(a,b)
    d=study.decide(records,2,dict(stress_pa=100000.,deadline_s=4.,requested_nm=4.,mass_kg=1.33))
    missing=d["scores"]["4.0/16"]
    assert missing["status"]=="unknown" and missing["missing"]==["mark_2/blocked"]
    assert missing["complete_elapsed_s"] is None and "4.0/16" not in d["frontier"]


def test_wrong_commissioning_or_trace_refused():
    a,b=sources()
    altered=deepcopy(b)
    altered["4.1"]["phases"]["hold"]["trace_sha256"]="0"*64
    with pytest.raises(ValueError,match="commissioning"):
        study.bind(a,altered)
    b["4.0"]["original_trace_sha256"][1]="f"*64
    with pytest.raises(ValueError,match="baseline traces"):
        study.bind(a,b)
