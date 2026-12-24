"""Verify a complete synthetic static demonstration evaluation batch before ingestion.

Usage: python -m projects.manipulator.embodiment_demo_batch_receipt DEMO.json ROWS.jsonl
The receipt binds every source sample to the three registered arms, nominal solver
seed, and archived result. Row order is arbitrary. File hashes bind the particular
bytes presented; caller-provided trusted hashes can additionally pin known files.
No IK is rerun. Reported numerical outcomes are not independently certified.
"""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_demo as demo
from . import embodiment_demo_split_audit as split


def receipt(source, evaluations, *, expected_split=None, source_sha256=None, rows_sha256=None):
    doc, source_id = demo.load_demo(source, expected_split)
    if source_sha256 is not None and source_sha256 != source_id:
        raise ValueError("Source file hash mismatch")
    raw = Path(evaluations).read_bytes()
    rows_id = hashlib.sha256(raw).hexdigest()
    if rows_sha256 is not None and rows_sha256 != rows_id:
        raise ValueError("Evaluation file hash mismatch")
    digest = demo._digest
    group = digest([doc["frame"],doc["units"],doc["samples"]])
    stock = demo.build_arm()
    designs = {}
    for change in (-.02,0.,.02):
        arm = demo._changed_forearm_length(stock,change)
        designs[digest(arm.model_dump(mode="json"))] = (change, [j.name for j in arm.actuated_joints()])
    seen = {}
    for line_number,line in enumerate(raw.splitlines(),1):
        row = json.loads(line,object_pairs_hook=demo._unique_fields)
        split.check_row(row,{source_id:(group,doc)},{group:doc})
        if row["schema"] != split.DEMO:
            raise ValueError("Expected static direct evaluation")
        index, design = row["sample"], row.get("design_sha256")
        if not isinstance(design,str) or design not in designs or (index,design) in seen:
            raise ValueError(f"Unknown or repeated sample/design at line {line_number}")
        change, joints = designs[design]
        sample = doc["samples"][index]
        expected = dict(demo_id=doc["demo_id"],frame=doc["frame"],time_s=sample["t"],target_m=sample["xyz"],
                        provenance=doc["provenance"],permitted_use=doc["permitted_use"],initial_q_rad=demo.SEED,
                        joint_names=joints,forearm_change_m=change,assumed_density_kg_m3=2700.,payload_kg=0.,
                        output_limits_nm=[10.]*6,position_tolerance_m=.005,iterations_per_seed=100,
                        row_id=digest(["demo_eval.v1",doc["content_sha256"],design,index]))
        for field,value in expected.items():
            if digest(row.get(field)) != digest(value):
                raise ValueError(f"Wrong {field} at line {line_number}")
        for field in ("retarget_q_rad","static_holding_torque_nm","output_headroom_nm"):
            vector = row.get(field)
            if not isinstance(vector,list) or len(vector)!=len(joints) or not all(demo._finite(x) for x in vector):
                raise ValueError(f"Invalid {field} at line {line_number}")
        error = row.get("retarget_error_m")
        within = row.get("within_joint_limits")
        if not demo._finite(error) or error < 0 or type(within) is not bool:
            raise ValueError(f"Invalid IK result at line {line_number}")
        status, success, torque = row.get("position_status"), row.get("success"), row.get("torque_passes")
        if (status not in ("reached","unresolved","outside_reach_bound") or type(success) is not bool
                or (status=="reached") != (within and error <= row["position_tolerance_m"])
                or type(torque) is not bool or torque != all(x>=0 for x in row["output_headroom_nm"])
                or success != (status=="reached" and torque)):
            raise ValueError(f"Inconsistent status at line {line_number}")
        seen[index,design] = dict(sample=index,design_sha256=design,pair_id=row["pair_id"],row_id=row["row_id"],
                                  row_sha256=digest(row),position_status=status,success=success)
    if len(seen) != len(doc["samples"])*len(designs):
        raise ValueError("Incomplete sample/design roster")
    return dict(schema="daedalus.demo_batch_receipt.v1",scope=__doc__,demo_id=doc["demo_id"],split=doc["split"],
                provenance=doc["provenance"],permitted_use=doc["permitted_use"],source_file_sha256=source_id,
                content_sha256=doc["content_sha256"],evaluation_file_sha256=rows_id,trajectory_group_id=group,
                initial_q_sha256=digest(demo.SEED),rows=[seen[key] for key in sorted(seen)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    parser.add_argument("evaluations",type=Path)
    parser.add_argument("--expected-split")
    parser.add_argument("--source-sha256")
    parser.add_argument("--rows-sha256")
    try:
        print(json.dumps(receipt(**vars(parser.parse_args())),sort_keys=True,indent=2,allow_nan=False))
    except (ValueError,OSError) as exc:
        parser.error(str(exc))
