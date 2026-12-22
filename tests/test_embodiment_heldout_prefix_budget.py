import json
import math
from pathlib import Path

import pytest

from projects.manipulator import embodiment_heldout_prefix_budget as budget


def test_thresholds_at_and_one_float_below_each_reachable_prefix():
    doc = budget.study()
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-heldout-prefix-budget-v1.json"
    assert doc == json.loads(path.read_bytes())
    source = budget.load(*budget.SOURCE)
    for case, original in zip(doc["cases"], source["cases"], strict=True):
        for policy, results in case["policies"].items():
            rows = [r for r in original["rows"] if r["policy"] == policy]
            for record in results:
                subset = rows[:record["sites"]]
                limit = record["minimum_rating_nm"]
                if any(r["holding"] is None for r in subset):
                    assert limit is None and not record["witnesses"]
                    continue
                loads = [abs(x) for r in subset for x in r["holding"]["loaded_nm"]]
                assert all(x<=limit for x in loads)
                assert any(x>math.nextafter(limit, -math.inf) for x in loads)
    longs = [c for c in doc["cases"] if c["minimum_rating_for_both_nm"][2] is not None]
    assert [c["minimum_rating_for_both_nm"][2] for c in longs] == pytest.approx([4.580788,4.875977,5.160433])
    assert all(c["minimum_rating_for_both_nm"][-1] is None for c in doc["cases"])


def test_first_failure_blocks_later_pose_and_ties_preserved():
    def row(i, torques):
        return dict(sample=i,holding={"loaded_nm":torques} if torques else None,
                    ik_status="reached" if torques else "outside_reach_bound",pose_sha256=str(i))
    rows = [row(0,[-2,2]),row(1,None),row(2,[9,0])]
    records = budget.prefixes(rows,["a","b"])
    assert len(records[0]["witnesses"]) == 2
    assert records[2]["minimum_rating_nm"] is None
    assert records[2]["first_unassessed"]["sample"] == 1
