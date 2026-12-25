from copy import deepcopy

import pytest

from scripts.audit_app_stress_texture import reference
from scripts.build_app_return_evidence import packet
from scripts.summarize_app_return_resources import summarize


def test_identity_and_rejected_budget_remain_visible():
    source = reference("surface-128-512.glb")
    p = packet("stress-base", source, 2, texture_registration=True,
               surface_topology=True, resource_profile=True)
    limit = p["resource_profile"]["supplied"]["hypothetical_payload_bytes"]
    result = summarize([p], limit)
    assert result["eligible_frontier_sha256"] == [p["supplied_sha256"]]
    assert all(v == 0 for v in result["rows"][0]["savings_fraction"].values())
    rejected = summarize([p], limit-1)
    assert rejected["selected_sha256"] is None
    assert rejected["rows"][0]["failed_screens"] == ["payload"]
    broken = deepcopy(p)
    broken["resource_profile"]["source"]["bytes"] = 0
    with pytest.raises(ValueError, match="denominator"):
        summarize([broken], limit)
