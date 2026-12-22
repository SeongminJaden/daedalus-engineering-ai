import json
from pathlib import Path

import pytest

from projects.manipulator.embodiment_demo_pair_coverage import coverage

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def inputs(suffix):
    return [DATA / f"embodiment-demo{suffix}-v1.json", DATA / "embodiment-policy-v1.json",
            *[DATA / f"embodiment-{kind}{suffix}-evaluation-v1.jsonl" for kind in ("demo", "policy")]]


@pytest.mark.parametrize("suffix,split", [("-development", "development"), ("", "held_out")])
def test_registered_pairs(suffix, split):
    result = coverage(*inputs(suffix))
    assert result["split"] == split
    assert len(result["pairs"]) == 12 and result["independent_trajectories"] == 1
    assert len({r["design_sha256"] for r in result["pairs"]}) == 3


@pytest.mark.parametrize("fault", ["drop_design", "duplicate", "policy", "target", "seed", "row_id"])
def test_corrupted_pair(fault, tmp_path):
    files = inputs("-development")
    rows = [json.loads(l) for l in files[-1].read_text().splitlines()]
    if fault == "drop_design":
        rows = [r for r in rows if r["forearm_change_m"] != .02]
    elif fault == "duplicate":
        rows[-1] = rows[0]
    elif fault == "policy":
        rows[0]["policy_file_sha256"] = "0"*64
    elif fault == "target":
        rows[0]["observation"][1][0] += .01
    elif fault == "seed":
        rows[0]["seed_q_rad"][0] += .01
    else:
        rows[0]["row_id"] = rows[1]["row_id"]
    files[-1] = tmp_path / "altered.jsonl"
    files[-1].write_text("\n".join(map(json.dumps, rows)))
    with pytest.raises(ValueError):
        coverage(*files)
