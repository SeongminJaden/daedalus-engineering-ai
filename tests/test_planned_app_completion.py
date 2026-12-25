from copy import deepcopy
import json

import pytest

from scripts.bind_app_control_completion import planned_completion
from scripts.build_app_return_evidence import packet
from scripts.compare_app_conveyor_sections import digest, source_bytes


def record(case="smoke", source=None, tolerance=.1):
    if source is None:
        source = source_bytes("conveyor-4.glb")
    evidence = json.loads(json.dumps(packet(case, source, tolerance), allow_nan=False))
    a, b = digest(source), evidence["supplied_sha256"]
    return dict(manual_receipt_verified=True, billing_final_verified=True, control_pass_verified=True,
                verification_reference="synthetic", input_sha256=a, packet=evidence,
                receipt=dict(schema="daedalus.beta_run_receipt.v1", track="app", run_id="synthetic",
                             input_sha256=a, output_sha256=b, status="completed", build="test", preset="test",
                             receipt_reference="test", elapsed_seconds=1, quoted_credits=2, posted_debit=1))


def test_planned_case_requires_exact_source_and_actual_screen():
    good = record()
    assert planned_completion(good) == good["input_sha256"]
    wrong_case = deepcopy(good)
    wrong_case["packet"]["case_id"] = "roller"
    with pytest.raises(ValueError, match="source mismatch"):
        planned_completion(wrong_case)
    missing = deepcopy(good)
    missing["packet"]["measurement"].pop("sections")
    with pytest.raises(ValueError, match="passing local screen"):
        planned_completion(missing)
    missing = deepcopy(good)
    missing["packet"]["measurement"].pop("schema")
    with pytest.raises(ValueError, match="schema mismatch"):
        planned_completion(missing)
    missing = deepcopy(good)
    missing["packet"].pop("case_id")
    with pytest.raises(ValueError, match="Unknown planned"):
        planned_completion(missing)


def test_planned_section_and_texture_cases_accept_real_local_packets():
    from scripts import (compare_app_bin_aisles as bins, compare_app_cable_sections as cable,
                         compare_app_color_target as color, compare_app_inspection_contrast as inspection,
                         compare_app_louver_sections as louver)

    for case, source, tolerance in (("roller", source_bytes("conveyor-16.glb"), .1),
                                    ("louver", louver.source_bytes(), .1),
                                    ("bin", bins.source_bytes(), .1),
                                    ("cable", cable.source_bytes(), .1),
                                    ("color", color.source_bytes(), 2),
                                    ("inspection", inspection.source_bytes(), 2)):
        evidence = record(case, source, tolerance)
        assert planned_completion(evidence) == evidence["input_sha256"]


def test_preparation_commands_reject_incomplete_prerequisite(tmp_path):
    import subprocess
    import sys

    evidence = record()
    evidence["packet"]["measurement"] = dict(source_sha256=evidence["input_sha256"],
                                              supplied_sha256=evidence["packet"]["supplied_sha256"])
    receipt = tmp_path / "private.json"
    receipt.write_text(json.dumps(evidence))
    destination = tmp_path / "packet"
    result = subprocess.run([sys.executable, "-m", "scripts.prepare_app_single_case", "--case", "roller",
                             "--payload-limit-bytes", "134217728", "--output-dir", str(destination),
                             "--verified-completion", str(receipt)], capture_output=True, text=True, timeout=20)
    assert result.returncode != 0 and "measurement schema mismatch" in result.stderr
    assert not destination.exists()
    result = subprocess.run([sys.executable, "-m", "scripts.preflight_app_case", "roller", "unused.glb",
                             "--payload-limit-bytes", "134217728", "--verified-completion", str(receipt)],
                            capture_output=True, text=True, timeout=20)
    assert result.returncode != 0 and "measurement schema mismatch" in result.stderr


def test_planned_stress_rejects_permissive_limits():
    from scripts.audit_app_stress_texture import reference

    evidence = record("stress-base", reference("surface-128-512.glb"), 2)
    evidence["packet"] = packet("stress-base", reference("surface-128-512.glb"), 2,
                                texture_registration=True, surface_topology=True)
    assert planned_completion(evidence) == evidence["input_sha256"]
    altered = deepcopy(evidence)
    altered["packet"]["texture_registration"]["height_tolerance_mm"] = 10
    with pytest.raises(ValueError, match="quality limits"):
        planned_completion(altered)
