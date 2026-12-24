import json
from pathlib import Path

import pytest
from projects.manipulator.embodiment_demo_batch_receipt import receipt

DATA = Path(__file__).resolve().parents[1]/"docs/physical_ai"
SOURCE = DATA/"embodiment-demo-v1.json"
ROWS = DATA/"embodiment-demo-evaluation-v1.jsonl"


def test_held_out_receipt_and_development_control():
    result = receipt(SOURCE,ROWS,expected_split="held_out")
    assert (json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode() == (
        DATA/"embodiment-demo-batch-receipt-v1.json").read_bytes()
    assert len(result["rows"]) == 12 and sum(r["success"] for r in result["rows"]) == 8
    dev = receipt(DATA/"embodiment-demo-development-v1.json", DATA/"embodiment-demo-development-evaluation-v1.jsonl",
                  expected_split="development")
    assert dev["trajectory_group_id"] != result["trajectory_group_id"]
    assert sum(r["success"] for r in dev["rows"]) == 12


@pytest.mark.parametrize("case",["duplicate","missing","seed","target","status","unknown_design","duplicate_field",
                                  "missing_torque_vector","permission"])
def test_reject_malformed_and_mutated_batches(tmp_path,case):
    rows = [json.loads(line) for line in ROWS.read_text().splitlines()]
    if case=="duplicate":
        rows[0] = rows[1]
    elif case=="missing":
        rows.pop()
    elif case=="seed":
        rows[0]["initial_q_rad"][2] += .1
    elif case=="target":
        rows[0]["target_m"] = rows[3]["target_m"]
    elif case=="status":
        rows[0]["success"] = False
    elif case=="unknown_design":
        rows[0]["design_sha256"] = "0"*64
    elif case=="missing_torque_vector":
        del rows[0]["static_holding_torque_nm"]
    elif case=="permission":
        rows[0]["permitted_use"].append("training")
    body = "\n".join(map(json.dumps,rows))
    if case=="duplicate_field":
        body = body.replace('{"assumed_density_kg_m3"', '{"demo_id":"duplicate","assumed_density_kg_m3"',1)
    output = tmp_path/"rows.jsonl"
    output.write_text(body)
    with pytest.raises(ValueError):
        receipt(SOURCE,output)


def test_expected_hash_and_order_distinction(tmp_path):
    r = receipt(SOURCE,ROWS)
    reordered = tmp_path/"reordered.jsonl"
    reordered.write_text("\n".join(reversed(ROWS.read_text().splitlines()))+"\n")
    v = receipt(SOURCE,reordered,source_sha256=r["source_file_sha256"])
    assert v["rows"] == r["rows"] and v["evaluation_file_sha256"] != r["evaluation_file_sha256"]
    with pytest.raises(ValueError,match="hash"):
        receipt(SOURCE,reordered,rows_sha256=r["evaluation_file_sha256"])
    with pytest.raises(ValueError,match="split"):
        receipt(SOURCE,ROWS,expected_split="development")
