"""Advance one pair, in order, after authenticating the previous checkpoint and development receipt."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial

from . import embodiment_transfer_closed_loop_v2 as v2

runner=v2.v1


def validate(manifest,protocol,parent,index):
    cells=protocol["evaluation_cells_per_target"]
    if not 0<=index<=len(cells):
        raise ValueError("Invalid cell index")
    sources=parent["source_sha256"]
    if (sources.get(runner.COMMANDS)!=runner.COMMANDS_SHA or
        sources.get(runner.fixture.PROTOCOL)!=runner.fixture.PROTOCOL_SHA or
        sources.get(runner.cmds.qualification.MANIFEST)!=runner.cmds.qualification.MANIFEST_SHA):
        raise ValueError("Parent frozen input mismatch")
    base=runner.evidence.single.checkpoint()
    sha=base["sources"][runner.SCHEDULE]
    source=runner.fixture.load(runner.SCHEDULE,sha)
    old,=(c["trial"] for c in source["cases"] if c["assignment"]=="matched" and c["velocity_phase"]==0)
    receipt=parent["development_parity"]
    if (receipt["task_id"]!=source["task_id"] or receipt["source_sha256"]!=sha
            or not v2.direct_match(receipt,runner.fixture.digest(old))):
        raise ValueError("Unverified development parity")
    expected=[(t,cell) for cell in cells[:index] for t in manifest["tasks"]]
    if len(parent["cases"])!=len(expected):
        raise ValueError("Missing or previously executed cell")
    for case,(task,cell) in zip(parent["cases"],expected,strict=True):
        if ((case["task_id"],case["task_sha256"],case["condition"])!=(task["task_id"],task["task_sha256"],cell)
                or case["status"] not in ("excluded","pass","fail")):
            raise ValueError("Parent assignment mismatch")
    check=runner.report(manifest,protocol,receipt,parent["cases"])
    if any(parent[k]!=check[k] for k in ("roster","assigned_cases","executed_cases")):
        raise ValueError("Parent roster does not match recorded cases")


def extend(version,parent_sha):
    index=version-1
    manifest,protocol=runner.cmds.qualification.assets()
    name=f"embodiment-transfer-closed-loop-v{version-1}.json"
    parent=runner.fixture.load(name,parent_sha)
    if parent["schema"]!=f"daedalus.transfer_closed_loop.v{version-1}":
        raise ValueError("Parent schema mismatch")
    if index >= len(protocol["evaluation_cells_per_target"]):
        raise ValueError("No remaining registered pair")
    validate(manifest,protocol,parent,index)
    names=[t["task_id"] for t in manifest["tasks"]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        added=list(pool.map(partial(runner.riser,cell_index=index),names))
    if ([c["task_id"] for c in added]!=names or
        any(c["condition"]!=protocol["evaluation_cells_per_target"][index] for c in added)):
        raise ValueError("Unexpected new replay coordinates")
    report=runner.report(manifest,protocol,parent["development_parity"],parent["cases"]+added)
    report.update({k:v for k,v in parent.items() if k.endswith("_wall_comparison") or k=="wall_delta_summary"})
    report.update(schema=f"daedalus.transfer_closed_loop.v{version}",parent_file=name,parent_sha256=parent_sha,
                  added_cases=len(added),progress="next_pair_assessed",scope=parent["scope"])
    return report
