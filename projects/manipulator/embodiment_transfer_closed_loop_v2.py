"""Verify direct full-record development digest parity and advance the second registered riser cell."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import sys

from . import embodiment_transfer_closed_loop as v1

PARENT = "embodiment-transfer-closed-loop-v1.json"
PARENT_SHA = "db35abefc219b38c939c22575e163e7f6a97f6631f1de4e147c4e1a270b06a48"


def direct_match(receipt, expected):
    return (isinstance(expected,str) and len(expected)==64 and all(ch in "0123456789abcdef" for ch in expected)
            and receipt.get("complete_value_parity") is True and receipt.get("canonical_digest_match") is True
            and receipt.get("sample_count")==768 and receipt.get("live_replay_sha256")==expected
            and receipt.get("archived_trial_sha256")==expected)


def advance(manifest, protocol, parent, receipt):
    cells=protocol["evaluation_cells_per_target"]
    names=[t["task_id"] for t in manifest["tasks"]]
    cases=parent["cases"]
    if ([c["task_id"] for c in cases]!=names or any(c["condition"]!=cells[0] for c in cases)
            or parent["executed_cases"]!=2 or parent["assigned_cases"]!=24):
        raise ValueError("Unexpected parent coverage")
    matched=direct_match(receipt,parent["development_parity"]["archived_trial_sha256"])
    added=[]
    if matched:
        print("Verified direct full-record parity. Starting matched half-bin riser pair.",file=sys.stderr,flush=True)
        with ProcessPoolExecutor(max_workers=2) as pool:
            added=list(pool.map(partial(v1.riser,cell_index=1),names))
        if [c["task_id"] for c in added]!=names or any(c["condition"]!=cells[1] for c in added):
            raise ValueError("Unexpected new replay coordinates")
    report=v1.report(manifest,protocol,receipt,cases+added)
    report.update(schema="daedalus.transfer_closed_loop.v2",parent_file=PARENT,parent_sha256=PARENT_SHA,
                  added_cases=len(added),progress="next_pair_assessed" if matched else "development_digest_parity_blocked",
                  scope="Cumulative frozen development-gated rigid replay and sampled one-way structural estimates. "
                        "Untested conditions remain unexecuted.")
    return report


def study():
    manifest,protocol=v1.cmds.qualification.assets()
    parent=v1.fixture.load(PARENT,PARENT_SHA)
    return advance(manifest,protocol,parent,v1.parity(protocol))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
