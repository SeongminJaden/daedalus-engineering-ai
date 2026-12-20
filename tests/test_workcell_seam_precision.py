import json

import pytest

from scripts.check_workcell_parent import CONTROL
from scripts.workcell_seam_precision import study


def test_local_rebasing_preserves_the_offset_before_export():
    report = study()
    archived = json.loads(CONTROL.with_name("workcell-seam-precision-v1.json").read_bytes())
    assert report["source_sha256"] == archived["source_sha256"]
    local, middle, distant = report["results"]
    assert [r["x_origin_m"] for r in report["results"]] == [0, 64, 4096]
    assert all(1.9 < d < 2.1 for d in local["recovered_offsets_um"])
    assert sorted(middle["recovered_offsets_um"]) == pytest.approx([0, 0, 7.62939453125])
    for row in [local, middle]:
        assert not row["identical_bytes"] and not row["closed_after_welding"]
        assert row["blocked"] is None
    assert distant["identical_bytes"] and distant["closed_after_welding"]
    assert distant["recovered_offsets_um"] == [0, 0, 0]
    assert distant["blocked"] == ["bushing-1-7"]
    assert distant["minimum_clearance_um"] == pytest.approx(archived["results"][-1]["minimum_clearance_um"])
