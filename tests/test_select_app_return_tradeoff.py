from copy import deepcopy

import pytest

from scripts.audit_app_stress_texture import reference
from scripts.build_app_return_evidence import packet
from scripts.select_app_return_tradeoff import select


def test_real_source_packet_and_budget_rejection():
    source = reference("surface-128-512.glb")
    p = packet("stress-base", source, 2, texture_registration=True,
               surface_topology=True, resource_profile=True)
    payload = p["resource_profile"]["supplied"]["hypothetical_payload_bytes"]
    assert select([p], payload)["selected_sha256"] == p["supplied_sha256"]
    bad = select([p], payload-1)
    assert bad["selected_sha256"] is None
    assert bad["rows"][p["supplied_sha256"]]["failed_screens"] == ["payload"]
    with pytest.raises(ValueError, match="duplicate"):
        select([p, p], payload)
    changed = deepcopy(p)
    changed["boundary_registration"]["supplied_sha256"] = "a"*64
    with pytest.raises(ValueError, match="mismatched"):
        select([changed], payload)
