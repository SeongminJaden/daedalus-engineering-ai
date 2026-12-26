import json
from pathlib import Path

import pytest

from scripts import audit_web_bank_motion_topology as bank_audit
from scripts import plan_app_occlusion_robust_stereo as stereo
from scripts import plan_web_bushing_bank as bank

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_occlusion_plan_reproduces_and_preserves_tradeoff():
    result = stereo.audit()
    assert result == json.loads((ROOT / "app-occlusion-stereo-plan-v1.json").read_text())
    rows = {r["layout"]: r for r in result["layouts"]}
    assert rows["front"]["states"]["lifted"]["landmark_count"] == 6
    assert rows["elevated"]["states"]["lifted"]["landmark_count"] == 9
    assert result["selected_layout"] == "front"
    assert rows["elevated"]["states"]["lifted"]["max_center_mm"] > rows["front"]["states"]["lifted"]["max_center_mm"]


def test_bank_connectivity_rejects_missing_or_damaged_nodes():
    report = json.loads((ROOT / "web-bank-motion-topology-v1.json").read_text())
    names = bank.NAMES[:12]
    comparison = dict(missing_nodes=[], added_nodes=[], changed_nodes=report["changed_nodes"])
    assert bank_audit.connectivity(comparison, names)
    assert not bank_audit.connectivity(dict(comparison, missing_nodes=["pin"]), names)
    assert not bank_audit.connectivity(comparison, names[:-1])


def test_bank_gate_binds_motion_report_to_candidate():
    report = json.loads((ROOT / "web-bank-motion-topology-v1.json").read_text())
    result = bank.local_checks(report["candidate_sha256"], report["source_sha256"])
    assert result["pin_pair_lower_bound_mm"] > 0
    with pytest.raises(ValueError):
        bank.local_checks("invalid", report["source_sha256"])


def test_bank_motion_topology_reproduces():
    assert bank_audit.audit() == json.loads((ROOT / "web-bank-motion-topology-v1.json").read_text())
