from copy import deepcopy
import json

import pytest

from projects.manipulator import embodiment_transfer_fixture as f


def hashed(row):
    row["task_sha256"] = f.digest({k:v for k,v in row.items() if k != "task_sha256"})
    return row


def test_frozen_manifest():
    d = f.generate()
    assert json.loads((f.ROOT / "embodiment-transfer-fixture-v1.json").read_bytes()) == d
    assert d["spec_sha256"] == f.digest({k:v for k,v in d.items() if k != "spec_sha256"})
    assert d["assignment"]["total_assigned"] == 24 and d["assignment"]["executed_cases"] == 0
    assert [t["start"]["position_m"] for t in d["tasks"]] == [[.36,.115,.005], [.36,.145,.005]]
    assert [t["finish"]["position_m"] for t in d["tasks"]] == [[.385,.13,.045], [.385,.16,.045]]
    assert len(d["duplication_audit"]["previous_task_ids"]) == 4
    assert len({t["task_sha256"] for t in d["tasks"]}) == 2


@pytest.mark.parametrize("mutation", ["digest", "id", "lineage", "split", "wrapped_pose", "translated_reverse"])
def test_duplicate_checks(mutation):
    d = f.generate()
    old = f.load(f.PRIOR, d["source_sha256"][f.PRIOR])["tasks"]
    new = deepcopy(d["tasks"])
    r = new[0]
    if mutation == "digest":
        r["task_sha256"] = "invalid"
    elif mutation in ("id", "lineage", "split"):
        key = "task_id" if mutation == "id" else mutation
        r[key] = old[0][key]
    elif mutation == "wrapped_pose":
        r["start"] = deepcopy(old[0]["finish"])
        r["start"]["extrinsic_xyz_deg"][0] += 360.
    else:
        for k, prior in (("start","finish"), ("finish","start")):
            r[k] = deepcopy(old[0][prior])
            r[k]["position_m"][0] += .07
    if mutation != "digest":
        hashed(r)
    with pytest.raises(ValueError):
        f.audit(new,old)
