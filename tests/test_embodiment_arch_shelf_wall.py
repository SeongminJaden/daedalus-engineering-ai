import json
import pytest
from projects.manipulator import embodiment_arch_shelf_wall as cross


def test_complete_tasks_and_explicit_effort_gap():
    artifact=json.loads((cross.paired.middle.prior.previous.adapter.ROOT/"embodiment-arch-shelf-wall-v1.json").read_text())
    assert artifact==cross.study()
    tasks=artifact["tasks"]
    assert len({r["task_id"] for r in tasks})==3
    assert [r["scheduled_post_start"] for r in tasks]==[3,3,2]
    assert tasks[-1]["joint_rms_nm"] is None and all(len(r["joint_rms_nm"])==6 for r in tasks[:2])


@pytest.mark.parametrize("field",["checkpoint_sha256","kp","design_sha256","phase"])
def test_reject_unmatched_source(field):
    load=cross.paired.middle.prior.base.retime.policy.segments.load
    first,second,shelf=[load(*s) for s in (*cross.paired.SOURCES,cross.SHELF)]
    if field=="design_sha256":
        next(w for w in shelf["walls"] if w["wall_mm"]==3)[field]="wrong"
    else:
        shelf[field]="wrong"
    with pytest.raises(ValueError):
        cross.compare(first,second,shelf)
