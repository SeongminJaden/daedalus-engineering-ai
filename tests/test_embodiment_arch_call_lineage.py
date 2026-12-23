import json
import subprocess
import sys

import pytest

from projects.manipulator import embodiment_arch_call_lineage as lineage


def test_registered_evaluation_and_failed_knot():
    result = lineage.audit()
    assert (result["family_group"], result["split"], result["knot"]) == ("arch", "held_out", 2)
    assert result["training_families"] == ["dogleg", "terrace"]
    assert result["permitted_use"] == ["offline_static_evaluation"]
    assert not result["ik_success"] and not result["goal_pass"]


@pytest.mark.parametrize("case", ["relabel", "missing_demo", "changed_checkpoint", "valid_call_wrong_knot", "added_family"])
def test_rejects_contradictory_or_missing_lineage(tmp_path, case):
    call = json.loads(lineage.DEFAULT_CALL.read_bytes())
    if case == "relabel":
        call["source_split"] = "development"
    elif case == "missing_demo":
        del call["synthetic_source_sha256"]
    elif case == "changed_checkpoint":
        call["contract"]["checkpoint_sha256"] = "0"*64
    elif case == "added_family":
        call["family_group"] = "terrace"
    else:
        call["knot"] = 1
        assert lineage.clone.infer(call["request"]) == call["response"]
    path = tmp_path / "call.json"
    path.write_text(json.dumps(call))
    with pytest.raises(ValueError, match="Saved call"):
        lineage.audit(path)



def test_cli_receipt_reproduces_archive_bytes(tmp_path):
    archived = (lineage.clone.ROOT / "embodiment-arch-call-lineage-v1.json").read_bytes()
    cli = [sys.executable, "-m", "projects.manipulator.embodiment_arch_call_lineage"]
    stdout = subprocess.run(cli, capture_output=True, check=True, timeout=30).stdout
    output = tmp_path / "receipt.json"
    subprocess.run([*cli, "--output", str(output)], check=True, timeout=30)
    assert output.read_bytes() == stdout == archived
