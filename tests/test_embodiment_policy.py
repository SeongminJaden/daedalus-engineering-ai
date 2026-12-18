import json
from pathlib import Path

import pytest

from projects.manipulator.embodiment_demo import demo_rows
from projects.manipulator.embodiment_policy import _digest, load_policy, policy_rows


DATA = Path(__file__).resolve().parents[1]/"docs/physical_ai"
POLICY = DATA/"embodiment-policy-v1.json"
DEMO = DATA/"embodiment-demo-v1.json"


def test_unity_fixture_replays_demo_with_paired_observations():
    controls = {(r["pair_id"],r["design_sha256"]):r for r in demo_rows(DEMO)}
    rows = list(policy_rows(POLICY,DEMO,"held_out"))
    assert rows == list(policy_rows(POLICY,DEMO))
    assert len(rows)==len({r["row_id"] for r in rows})==12
    for row in rows:
        control = controls[row["pair_id"],row["design_sha256"]]
        assert row["command_target_m"]==pytest.approx(control["target_m"])
        assert row["success"]==control["success"]
        assert row["goal_error_m"]==pytest.approx(control["retarget_error_m"])


@pytest.mark.parametrize("field",["frame","axes","mapping","digest","kind"])
def test_unsupported_or_tampered_contract(tmp_path,field):
    doc = json.loads(POLICY.read_bytes())
    if field=="frame":
        doc["observation"]["frame"]="tool_local"
    elif field=="axes":
        doc["action"]["axes"].reverse()
    elif field=="mapping":
        doc["mapping"]="absolute_angles"
    elif field=="kind":
        doc["kind"]="learned_checkpoint"
    else:
        doc["gain"]=.1
    if field!="digest":
        doc.pop("content_sha256")
        doc["content_sha256"]=_digest(doc)
    path = tmp_path/"policy.json"
    path.write_text(json.dumps(doc))
    with pytest.raises(ValueError):
        load_policy(path)


def test_zero_action_does_not_score_original_goal(tmp_path):
    doc = json.loads(POLICY.read_bytes())
    doc.pop("content_sha256")
    doc["gain"]=0.
    doc["content_sha256"]=_digest(doc)
    path = tmp_path/"zero.json"
    path.write_text(json.dumps(doc))
    rows = list(policy_rows(path,DEMO))
    assert all(r["command_screen"]["success"] and not r["success"] for r in rows)
