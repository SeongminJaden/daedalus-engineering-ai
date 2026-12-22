import json
import pytest
from projects.manipulator import embodiment_arch_origin_wall as wall


def test_paired_lineage_and_effort():
    src=wall.prior.base.retime.policy.segments.load(*wall.SOURCE)
    archive=json.loads((wall.prior.previous.adapter.ROOT/"embodiment-arch-origin-wall-v1.json").read_text())
    assert archive["origin_m"]==[.45,.20,.03]
    assert [r["policy"] for r in archive["results"]]==["teacher","clone"]
    for r in archive["results"]:
        base,new=r["cases"]
        old,=(c for c in src["runs"] if wall.middle.digest(c)==r["control_sha256"])
        assert [base["wall_mm"],new["wall_mm"]]==[2,3]
        assert old["run"]["sites"]==base["sites"] and old["structural"]["peaks"]==base["peaks"]
        assert wall.middle.digest(r["new_run"])==new["run_sha256"]
        assert [s["time_s"] for s in base["sites"]]==[s["time_s"] for s in new["sites"]]
        assert all(len(c["effort"]["joints"])==6 for c in (base,new))
        assert r["four_mm"]["run"] is None and r["four_mm"]["status"]=="unassessed"


def test_wrong_endpoint_rejected():
    src=wall.prior.base.retime.policy.segments.load(*wall.SOURCE)
    route,=(r for r in src["references"] if r["target_base_m"][0]==wall.ORIGIN_M)
    wrong,=(r for r in src["runs"] if r["policy"]=="clone" and r["record_id"]==route["record_id"] and r["shape"]=="40x80x2")
    with pytest.raises(ValueError,match="endpoint"):
        wall.evaluate((route,"clone",wrong))
