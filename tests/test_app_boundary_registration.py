from copy import deepcopy
import json
from pathlib import Path

from scripts.audit_app_boundary_registration import SOURCE, audit, compare, notch_control
from scripts.audit_app_stress_texture import reference
from scripts.bind_app_control_completion import boundary_contradicted, planned_completion
from scripts.build_app_return_evidence import packet


def test_notch_preserves_topology_but_moves_boundary():
    result = audit()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-boundary-control-v1.json"
    assert result == json.loads(path.read_text())
    for key in ("connected_components", "boundary_components", "euler"):
        assert result["source_topology"][key] == result["control_topology"][key]
    assert result["identity"]["status"] == "within_screen"
    assert result["notch"]["status"] == "outside_screen"
    assert result["notch"]["max_distance_mm"] > 1


def test_boundary_screen_rejects_inconsistent_reports_and_binds_completion():
    source = reference(SOURCE)
    screen = compare(SOURCE, source)
    assert not boundary_contradicted(screen)
    for key, value in (("max_distance_mm", .05), ("source_edges", 0), ("tolerance_mm", 10),
                       ("source_to_supplied_mm", float("nan"))):
        assert boundary_contradicted(dict(screen, **{key: value}))
    p = packet("stress-base", source, 2, texture_registration=True, surface_topology=True)
    a, b = p["measurement"]["source_sha256"], p["supplied_sha256"]
    record = dict(manual_receipt_verified=True, billing_final_verified=True, control_pass_verified=True,
                  verification_reference="synthetic", input_sha256=a, packet=p,
                  receipt=dict(schema="daedalus.beta_run_receipt.v1", track="app", run_id="synthetic",
                               input_sha256=a, output_sha256=b, status="completed", build="test",
                               preset="test", receipt_reference="test", elapsed_seconds=1,
                               quoted_credits=2, posted_debit=1))
    assert planned_completion(record) == a
    missing = deepcopy(record)
    missing["packet"].pop("boundary_registration")
    import pytest
    with pytest.raises(ValueError, match="passing local screen"):
        planned_completion(missing)

    wrong_source = deepcopy(record)
    wrong_source["packet"]["boundary_registration"]["source_sha256"] = "c" * 64
    with pytest.raises(ValueError, match="boundary_registration source"):
        planned_completion(wrong_source)
