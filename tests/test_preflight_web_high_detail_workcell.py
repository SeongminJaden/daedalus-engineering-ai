import copy
import json

import pytest

from scripts import preflight_web_high_detail_workcell as study


def test_reproduce_and_keep_live_checks_unverified():
    result = study.preflight()
    assert result == json.loads((study.ROOT / "web-high-detail-preflight-v1.json").read_bytes())
    base, detail = result["inputs"]
    assert base["archived_exact_jobs"] == [400]
    assert detail["archived_exact_jobs"] == []
    assert detail["inventory"]["triangles"] == 499146
    assert detail["mid_bore"]["min_radial_clearance_um"] > base["mid_bore"]["max_radial_clearance_um"]
    assert not any(result[k] for k in ("live_jobs_verified", "quote_verified",
                                        "balance_verified", "submission_authorized"))


def test_reject_mismatched_bore_evidence():
    report = json.loads((study.ROOT / study.BORE).read_bytes())
    hashes = [case["sha256"] for case in report["cases"]]
    bad = copy.deepcopy(report)
    bad["cases"][1]["bushings"][0]["name"] = "missing"
    with pytest.raises(ValueError, match="roster"):
        study.summarize_bores(bad, hashes)
    with pytest.raises(ValueError, match="pinned sources"):
        study.summarize_bores(report, hashes[::-1])
