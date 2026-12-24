"""Exact hollow-stock CAD measurements at twelve saved synthetic servo knots."""
import argparse
import hashlib
import json
from pathlib import Path

from . import embodiment_arch_interior_point_approach as geometry
from .embodiment_demo import _changed_forearm_length, _digest, build_arm

REPORT_SHA = "32b220435b5d9ac49515af92788528f1c9d328b46f416f32872c29d362433f29"


def project(report):
    """Keep source pairing, commanded and achieved state distinct, and all rejections."""
    cases = {}
    for case in report["cases"]:
        rows = []
        for record in case["records"]:
            result = record["result"]
            rows.append([record["time_s"], record["q_command_rad"], result["q_rad"] if result else None,
                         result["goal_pass"] if result else None, record["status"], record["rejected_joints"]])
        cases[case["design"]] = dict(design_sha256=case["design_sha256"], rows=rows)
    return dict(cases=cases, lineage=report["lineage"], replay_receipt_sha256=report["replay_receipt_sha256"])


# Compact extract from the pinned report. Each row is time, command, achieved q,
# source goal verdict, source status, rejected joints.
SAVED = dict(lineage={'content_sha256': 'b7fc11d77af109c2e5cc7118d73a95e957af9065e92fc2a45721c5bc45f891dd', 'demo_id': 'synthetic-joint-servo-001', 'expected_source_sha256': '0950be313186c094d700e45c4a2c70df759e237729661acf8507c63b168d2a7b', 'expected_split': 'development', 'frame': 'arm_base', 'joint_names': ['j1_base_yaw', 'j2_shoulder', 'j3_elbow', 'j4_wrist_roll', 'j5_wrist_pitch', 'j6_tool_roll'], 'permitted_use': ['paired_kinematic_replay', 'paired_servo_and_beam_simulation'], 'provenance': {'creator': 'Daedalus Engineering AI', 'kind': 'synthetic', 'permission_basis': 'Project-authored servo/beam simulation fixture', 'source': 'Original five-command step-and-hold test'}, 'reference_design_sha256': 'd5a90e5189d456d7e64154b36f882157723ce2cc2e9d4a029ac625fdb7b3d1dd', 'schema': 'daedalus.joint_trajectory_replay.v1', 'source_sha256': '0950be313186c094d700e45c4a2c70df759e237729661acf8507c63b168d2a7b', 'split': 'development', 'status': 'evaluated', 'trajectory_group_id': 'c10ab0ec63d15de3bc218e1ca5d779a17d8b4307086e18cc6dea300a6f04677a'},
             replay_receipt_sha256='f487263cf15a3000800a999b5b6f90260a5ebcddc85cdc1ad849e0bca450f5bc', cases={
    'short': dict(design_sha256='986df4fc219479683d608ea8c00b538948a5daf06a90ff2f83a6e4c633291a5e', rows=[
        [0.0, [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], False, 'sampled', []],
        [0.05, [0.081, -0.119, 0.159, 0.0, 0.04, 0.0], [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], False, 'sampled', []],
        [0.1, [0.082, -0.118, 0.158, 0.0, 0.04, 0.0], [0.08004499988388884, -0.11995515971457309, 0.1599553402364652, -1.3409662018080503e-10, 0.03999972190225933, 1.446988743347803e-10], False, 'sampled', []],
        [0.15000000000000002, [0.082, -0.118, 0.158, 0.0, 0.04, 0.0], [0.08019597371834626, -0.11980548262225452, 0.15980713145412595, -2.7766352221574424e-09, 0.03999745559841121, 2.9161055353991968e-09], False, 'sampled', []],
        [0.2, [0.082, -0.118, 4.0, 0.0, 0.04, 0.0], None, None, 'rejected_command', ['j3_elbow']],
    ]),
    'nominal': dict(design_sha256='d5a90e5189d456d7e64154b36f882157723ce2cc2e9d4a029ac625fdb7b3d1dd', rows=[
        [0.0, [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], True, 'sampled', []],
        [0.05, [0.081, -0.119, 0.159, 0.0, 0.04, 0.0], [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], True, 'sampled', []],
        [0.1, [0.082, -0.118, 0.158, 0.0, 0.04, 0.0], [0.08004499988684023, -0.11995516148887428, 0.1599553309208017, -1.3783058560828848e-10, 0.03999972795692765, 1.482679140167022e-10], False, 'sampled', []],
        [0.15000000000000002, [0.082, -0.118, 0.158, 0.0, 0.04, 0.0], [0.08019597375109873, -0.11980549867443274, 0.1598070459436929, -2.8350629172138664e-09, 0.03999751143344357, 2.973875172837056e-09], False, 'sampled', []],
        [0.2, [0.082, -0.118, 4.0, 0.0, 0.04, 0.0], None, None, 'rejected_command', ['j3_elbow']],
    ]),
    'long': dict(design_sha256='d8e1b55bca9b0f8886d520234204ddaf5c00febe7290bbaf184ca2203581e468', rows=[
        [0.0, [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], False, 'sampled', []],
        [0.05, [0.081, -0.119, 0.159, 0.0, 0.04, 0.0], [0.08, -0.12, 0.16, 0.0, 0.04, 0.0], False, 'sampled', []],
        [0.1, [0.082, -0.118, 0.158, 0.0, 0.04, 0.0], [0.08004499988971452, -0.11995516316158103, 0.15995532287603728, -1.4132954354421034e-10, 0.03999973318441848, 1.5160025737889048e-10], False, 'sampled', []],
        [0.15000000000000002, [0.082, -0.118, 0.158, 0.0, 0.04, 0.0], [0.08019597378297427, -0.11980551380446124, 0.15980697210168254, -2.8931196126511603e-09, 0.03999755964119623, 3.031126330450021e-09], False, 'sampled', []],
        [0.2, [0.082, -0.118, 4.0, 0.0, 0.04, 0.0], None, None, 'rejected_command', ['j3_elbow']],
    ]),
})
PROJECTION_SHA = 'f7e6f1b7023b9a5a4b3c5f198c53d559eb0eba01c429c49976e434c2495aded6'


def load_projection(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Servo report hash mismatch")
    return project(json.loads(raw))


def audit(saved=SAVED):
    if _digest(saved) != PROJECTION_SHA:
        raise ValueError("Saved projection hash mismatch")
    kernel = geometry.cad.require_kernel()
    result = dict(schema="daedalus.joint_demo_servo_stock.v1", report_sha256=REPORT_SHA,
                  projection_sha256=PROJECTION_SHA, lineage=saved["lineage"],
                  replay_receipt_sha256=saved["replay_receipt_sha256"], cases=[])
    for name, delta in (("short", -.02), ("nominal", 0.), ("long", .02)):
        case = saved["cases"][name]
        arm = _changed_forearm_length(build_arm(), delta)
        design_id = _digest(arm.model_dump(mode="json"))
        if design_id != case["design_sha256"]:
            raise ValueError("CAD design differs from servo plant")
        rows = []
        for i, (t, command, q, passed, status, rejected) in enumerate(case["rows"]):
            pair = _digest([saved["lineage"]["trajectory_group_id"], i])
            pairs = geometry.contacts(arm, q, kernel) if q is not None else None
            rows.append(dict(sample=i, time_s=t, pair_id=pair, row_id=_digest([pair, design_id]),
                             command_q_rad=command, achieved_q_rad=q, goal_pass=passed,
                             source_status=status, rejected_joints=rejected, stock_pairs=pairs))
        result["cases"].append(dict(design=name, design_sha256=design_id, rows=rows))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servo-report", type=Path, help="Optional exact published JSON for source parity")
    args = parser.parse_args()
    print(json.dumps(audit(load_projection(args.servo_report) if args.servo_report else SAVED),
                     sort_keys=True, indent=2, allow_nan=False))
