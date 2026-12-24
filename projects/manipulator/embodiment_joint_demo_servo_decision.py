"""Screen one pinned synthetic servo/CAD pairing with explicit caller constraints."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from .embodiment_pilot import _digest

SERVO = "32b220435b5d9ac49515af92788528f1c9d328b46f416f32872c29d362433f29"
CAD = "78c1c8e1850c64664fd19fb16f56b767b49bcc267d8f91a55f81c97f131e8ac3"
NAMES = ("short", "nominal", "long")
MINIMIZE = ("peak_applied_nm", "peak_root_stress_pa", "peak_tip_displacement_m")


def _load(path, expected):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError("Source report hash mismatch")
    return json.loads(raw)


def project(servo, cad):
    if servo["lineage"] != cad["lineage"] or cad["servo_sha256"] != SERVO:
        raise ValueError("Different source task or servo identity")
    result = dict(lineage=servo["lineage"], cases=[])
    for name, run, stock in zip(NAMES, servo["cases"], cad["cases"], strict=True):
        if run["design"] != name or stock["design"] != name or run["design_sha256"] != stock["design_sha256"]:
            raise ValueError("Invalid design pairing")
        rejected = []
        for measured, knot in zip(run["records"], stock["source_knots"], strict=True):
            obs = measured["result"]
            if (any(measured[k] != knot[k] for k in ("sample", "time_s", "row_id", "pair_id", "rejected_joints"))
                    or measured["status"] != knot["source_status"] or measured["q_command_rad"] != knot["command_q_rad"]
                    or (obs and obs["q_rad"]) != knot["achieved_q_rad"]
                    or (obs and obs["goal_pass"]) != knot["goal_pass"]):
                raise ValueError("Unmatched achieved state or rejection")
            if obs is None:
                if knot["stock_pairs"] is not None:
                    raise ValueError("Rejected command placed")
                rejected.append({k: knot[k] for k in ("sample", "row_id", "pair_id", "command_q_rad", "rejected_joints")})
        counts, gaps, overlap = {}, [], []
        for stage, rows in (("achieved", stock["source_knots"]), ("interpolated", stock["interiors"])):
            pairs = [p for r in rows for p in (r["stock_pairs"] or [])]
            counts[stage] = {label: dict(Counter(p["status"] for p in pairs if p["adjacent"] == adjacent))
                             for adjacent, label in ((True, "adjacent"), (False, "nonadjacent"))}
            gaps.extend(p["distance_mm"] for p in pairs if not p["adjacent"])
            overlap.extend(p["common_volume_mm3"] for p in pairs if p["adjacent"])
        result["cases"].append(dict(design=name, design_sha256=run["design_sha256"],
                                    **run["summary"], plant_stop=run["plant_stop"], rejected=rejected,
                                    counts=counts, minimum_nonadjacent_gap_mm=min(gaps),
                                    max_adjacent_common_volume_mm3=max(overlap)))
    return result


def verify_sources(servo_file, cad_file):
    data = project(_load(servo_file, SERVO), _load(cad_file, CAD))
    if _digest(data) != PROJECTION_SHA:
        raise ValueError("Derived design evidence mismatch")
    return data


def _dominates(a, b):
    x = [-a["goal_passes"], *(a[k] for k in MINIMIZE)]
    y = [-b["goal_passes"], *(b[k] for k in MINIMIZE)]
    return all(l <= r for l, r in zip(x, y)) and any(l < r for l, r in zip(x, y))


def screen(data, min_passes, max_nm, max_pa, max_tip_m, min_gap_mm):
    if _digest(data) != PROJECTION_SHA:
        raise ValueError("Design evidence hash mismatch")
    if type(min_passes) != int or not 0 <= min_passes <= 4:
        raise ValueError("Expected an integer minimum pass count from zero to four")
    for x in (max_nm, max_pa, max_tip_m, min_gap_mm):
        if type(x) not in (float, int) or not math.isfinite(x) or x < 0:
            raise ValueError("Supply finite nonnegative limits")
    report = dict(schema="daedalus.joint_demo_servo_decision.v1", servo_sha256=SERVO, cad_sha256=CAD,
                  evidence_sha256=PROJECTION_SHA, lineage=data["lineage"],
                  limits=dict(min_goal_passes=min_passes, max_applied_nm=max_nm, max_root_stress_pa=max_pa,
                              max_tip_displacement_m=max_tip_m, min_nonadjacent_gap_mm=min_gap_mm),
                  hardware_eligible_designs=[], hardware_status="unassessed", cases=[])
    for case in data["cases"]:
        criteria = dict(goal_count=case["goal_passes"] >= min_passes,
                        applied_torque=case["peak_applied_nm"] <= max_nm,
                        root_stress=case["peak_root_stress_pa"] <= max_pa,
                        tip_displacement=case["peak_tip_displacement_m"] <= max_tip_m,
                        nonadjacent_gap=case["minimum_nonadjacent_gap_mm"] >= min_gap_mm,
                        unclipped=case["clipped_commands"] == 0, uninterrupted=case["plant_stop"] is None)
        flags = {group: all(set(stage[group]) == {"positive_gap"} for stage in case["counts"].values())
                 for group in ("adjacent", "nonadjacent")}
        common = all(criteria.values()) and flags["nonadjacent"]
        report["cases"].append(dict(**case, checks=criteria, positive_gaps_only=flags,
                                    nonadjacent_only=common, strict_all_stock=common and flags["adjacent"]))
    for scope in ("strict_all_stock", "nonadjacent_only"):
        eligible = [c for c in report["cases"] if c[scope]]
        report[scope+"_frontier"] = [c["design"] for c in eligible if not any(_dominates(b, c) for b in eligible)]
    return report

# Compact joined evidence, independently verifiable with --servo-report and --cad-report.
PROJECTION_SHA = '03c06b229a6be05c3b6c03fa2f9d4247c4babc4c402a434ac487db9581fde63f'
SAVED = {'lineage': {'content_sha256': 'b7fc11d77af109c2e5cc7118d73a95e957af9065e92fc2a45721c5bc45f891dd',
             'demo_id': 'synthetic-joint-servo-001',
             'expected_source_sha256': '0950be313186c094d700e45c4a2c70df759e237729661acf8507c63b168d2a7b',
             'expected_split': 'development',
             'frame': 'arm_base',
             'joint_names': ['j1_base_yaw',
                             'j2_shoulder',
                             'j3_elbow',
                             'j4_wrist_roll',
                             'j5_wrist_pitch',
                             'j6_tool_roll'],
             'permitted_use': ['paired_kinematic_replay', 'paired_servo_and_beam_simulation'],
             'provenance': {'creator': 'Daedalus Engineering AI',
                            'kind': 'synthetic',
                            'permission_basis': 'Project-authored servo/beam simulation fixture',
                            'source': 'Original five-command step-and-hold test'},
             'reference_design_sha256': 'd5a90e5189d456d7e64154b36f882157723ce2cc2e9d4a029ac625fdb7b3d1dd',
             'schema': 'daedalus.joint_trajectory_replay.v1',
             'source_sha256': '0950be313186c094d700e45c4a2c70df759e237729661acf8507c63b168d2a7b',
             'split': 'development',
             'status': 'evaluated',
             'trajectory_group_id': 'c10ab0ec63d15de3bc218e1ca5d779a17d8b4307086e18cc6dea300a6f04677a'},
 'cases': [{'design': 'short',
            'design_sha256': '986df4fc219479683d608ea8c00b538948a5daf06a90ff2f83a6e4c633291a5e',
            'clipped_commands': 0,
            'goal_passes': 0,
            'held_commands': 3,
            'material_allowable_pa': None,
            'peak_applied_nm': 3.324238822866931,
            'peak_root_stress_pa': 79370.1828760372,
            'peak_tip_displacement_m': 2.567977537006143e-07,
            'sampled_knots': 4,
            'structural_qualification': None,
            'plant_stop': None,
            'rejected': [{'sample': 4,
                          'row_id': 'd013535c28bff9379842e28bbbfba02e62c082ad3aadcbd750d281b2e2f7dd9b',
                          'pair_id': '1e4f3e6884763befc6a62098c9f2fe2acad1dc656adc30f684c9df4bc00540b8',
                          'command_q_rad': [0.082, -0.118, 4.0, 0.0, 0.04, 0.0],
                          'rejected_joints': ['j3_elbow']}],
            'counts': {'achieved': {'adjacent': {'positive_gap': 8,
                                                 'touch_or_unresolved': 8,
                                                 'positive_material_overlap': 4},
                                    'nonadjacent': {'positive_gap': 40}},
                       'interpolated': {'adjacent': {'positive_gap': 60,
                                                     'touch_or_unresolved': 60,
                                                     'positive_material_overlap': 30},
                                        'nonadjacent': {'positive_gap': 300}}},
            'minimum_nonadjacent_gap_mm': 63.67635807,
            'max_adjacent_common_volume_mm3': 85.2304611},
           {'design': 'nominal',
            'design_sha256': 'd5a90e5189d456d7e64154b36f882157723ce2cc2e9d4a029ac625fdb7b3d1dd',
            'clipped_commands': 0,
            'goal_passes': 2,
            'held_commands': 3,
            'material_allowable_pa': None,
            'peak_applied_nm': 3.572944900485444,
            'peak_root_stress_pa': 88697.84356893018,
            'peak_tip_displacement_m': 3.627760580481906e-07,
            'sampled_knots': 4,
            'structural_qualification': None,
            'plant_stop': None,
            'rejected': [{'sample': 4,
                          'row_id': 'f88087c8f122f07123ebb3eaf613cfaf69fa7f5fdb9101efac2ef853b4095485',
                          'pair_id': '1e4f3e6884763befc6a62098c9f2fe2acad1dc656adc30f684c9df4bc00540b8',
                          'command_q_rad': [0.082, -0.118, 4.0, 0.0, 0.04, 0.0],
                          'rejected_joints': ['j3_elbow']}],
            'counts': {'achieved': {'adjacent': {'positive_gap': 8,
                                                 'touch_or_unresolved': 8,
                                                 'positive_material_overlap': 4},
                                    'nonadjacent': {'positive_gap': 40}},
                       'interpolated': {'adjacent': {'positive_gap': 60,
                                                     'touch_or_unresolved': 60,
                                                     'positive_material_overlap': 30},
                                        'nonadjacent': {'positive_gap': 300}}},
            'minimum_nonadjacent_gap_mm': 63.67635807,
            'max_adjacent_common_volume_mm3': 85.2304611},
           {'design': 'long',
            'design_sha256': 'd8e1b55bca9b0f8886d520234204ddaf5c00febe7290bbaf184ca2203581e468',
            'clipped_commands': 0,
            'goal_passes': 0,
            'held_commands': 3,
            'material_allowable_pa': None,
            'peak_applied_nm': 3.8311420823307722,
            'peak_root_stress_pa': 98586.77029570007,
            'peak_tip_displacement_m': 4.960649303766717e-07,
            'sampled_knots': 4,
            'structural_qualification': None,
            'plant_stop': None,
            'rejected': [{'sample': 4,
                          'row_id': '31b7bc6fd0608ddd4ecadd41cf788dc3aea93e73c4c842f08087e3c068347d2a',
                          'pair_id': '1e4f3e6884763befc6a62098c9f2fe2acad1dc656adc30f684c9df4bc00540b8',
                          'command_q_rad': [0.082, -0.118, 4.0, 0.0, 0.04, 0.0],
                          'rejected_joints': ['j3_elbow']}],
            'counts': {'achieved': {'adjacent': {'positive_gap': 8,
                                                 'touch_or_unresolved': 8,
                                                 'positive_material_overlap': 4},
                                    'nonadjacent': {'positive_gap': 40}},
                       'interpolated': {'adjacent': {'positive_gap': 60,
                                                     'touch_or_unresolved': 60,
                                                     'positive_material_overlap': 30},
                                        'nonadjacent': {'positive_gap': 300}}},
            'minimum_nonadjacent_gap_mm': 63.67635807,
            'max_adjacent_common_volume_mm3': 85.2304611}]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--servo-report", type=Path)
    parser.add_argument("--cad-report", type=Path)
    parser.add_argument("--min-passes", type=int, required=True)
    for flag in ("max-nm", "max-pa", "max-tip-m", "min-gap-mm"):
        parser.add_argument("--"+flag, type=float, required=True)
    a = parser.parse_args()
    if bool(a.servo_report) != bool(a.cad_report):
        parser.error("Supply both report paths together")
    data = verify_sources(a.servo_report, a.cad_report) if a.servo_report else SAVED
    print(json.dumps(screen(data, a.min_passes, a.max_nm, a.max_pa, a.max_tip_m, a.min_gap_mm),
                     sort_keys=True, indent=2, allow_nan=False))
