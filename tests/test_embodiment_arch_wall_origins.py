import json
import pytest
from projects.manipulator import embodiment_arch_wall_origins as screen


def test_exact_reproduction_and_coverage():
    saved=json.loads((screen.middle.prior.previous.adapter.ROOT/"embodiment-arch-wall-origins-v1.json").read_text())
    assert saved==screen.study()
    assert len({g["task_id"] for g in saved["groups"]})==2
    assert [(r["passing_routes"],r["passing_deadlines"]) for r in saved["wall_summary"]]==[(1,5),(1,5)]
    assert {m["policy"] for m in saved["missing"]}=={"teacher","adapted_clone"}


@pytest.mark.parametrize("change",["geometry","policy","missing"])
def test_incompatible_records(change):
    load=screen.middle.prior.base.retime.policy.segments.load
    a,b=(load(*s) for s in screen.SOURCES)
    clone=next(g for g in b["results"] if g["policy"]=="clone")
    if change=="geometry":
        clone["cases"][1]["design_sha256"]="different"
    elif change=="policy":
        b["checkpoint_sha256"]="different"
    else:
        clone["cases"].pop()
    with pytest.raises(ValueError):
        screen.compare(a,b)
