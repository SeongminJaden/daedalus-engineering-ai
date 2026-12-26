import pytest

from scripts.plan_app_workcell_pair import CASES, PINS, plan


def receipt(i):
    name=CASES[i]
    return dict(file=name,source_sha256=PINS[name],run_id=f"synthetic-{i}",build="test-build",
                settings_sha256="a"*64,status="completed",output_sha256="b"*64,
                output_verified=True,measurement_complete=True)


def test_order_and_no_repeats():
    assert plan([])["next_case"]==CASES[0]
    assert plan([receipt(0)])["next_case"]==CASES[1]
    result=plan([receipt(0),receipt(1)])
    assert result["next_case"] is None and not result["spending_authorized"]
    failed=dict(receipt(0),status="failed")
    assert plan([failed])["next_case"] is None
    with pytest.raises(ValueError,match="baseline"):
        plan([receipt(1)])


def test_mismatched_settings_and_unverified_completion_refused():
    with pytest.raises(ValueError,match="differ"):
        plan([receipt(0),dict(receipt(1),settings_sha256="c"*64)])
    with pytest.raises(ValueError,match="evidence"):
        plan([dict(receipt(0),output_verified=False)])
    with pytest.raises(ValueError,match="duplicate"):
        plan([receipt(0),receipt(0)])
