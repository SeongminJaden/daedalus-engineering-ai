import json
import os
from pathlib import Path

import pytest

from scripts import evaluate_bushing_precision_transfer as transfer


def test_frozen_rule_rejects_changed_calibration(monkeypatch):
    rule = transfer.frozen_rule()
    assert rule["rule"]["bits"] == list(transfer.selector.BITS)
    monkeypatch.setattr(transfer, "CALIBRATION", (transfer.CALIBRATION[0], "0" * 64))
    with pytest.raises(ValueError, match="Changed precision"):
        transfer.frozen_rule()


def test_camera_summary_distinguishes_visibility_and_depth():
    rows = [dict(transitions={"visible_to_visible": 5, "visible_to_occluded": 2,
                              "occluded_to_visible": 1}, max_paired_visible_depth_error_mm=.2)]
    assert transfer.camera_summary(rows) == dict(node_views=1, changed_classes=3,
        lost_visible=2, max_paired_depth_error_mm=.2)


def test_transfer_preserves_constraints():
    path = os.getenv("PRECISION_TRANSFER_REPORT")
    report = json.loads(Path(path).read_bytes()) if path else transfer.run()
    assert report["source"] != report["calibration"]["source"]
    assert sum(report["selected_bits"].values()) + report["retained_source"] == 36
    assert report["selected_changed_sign"] == report["selected_unresolved"] == 0
    assert report["selected_max_metric_delta_um"] <= transfer.selector.MAX_DELTA_UM
    assert len(report["camera_nodes"]) == 3
    assert report["camera"]["selected"]["node_views"] == 9
    controls = {str(k): v for k, v in report["fixed_controls"].items()}
    assert controls["12"]["changed_sign"] > 0
