"""Measure sampled Euclidean distance between the gate and pallet bounding boxes."""
import argparse
import json
import struct
from pathlib import Path

import numpy as np

from scripts import review_workcell_gate_return as gate
from scripts import review_gate_hinge as hinge
from scripts.prepare_workcell_gate_transfer import build

SAMPLES = 201


def rectangle(pose):
    center, half, rotation, _ = pose
    axes = rotation[np.ix_([0, 2], [0, 2])]
    signs = np.array([[-1,-1], [1,-1], [1,1], [-1,1]])
    return center[[0,2]] + (signs * half[[0,2]]) @ axes.T


def point_edge_distance(point, a, b):
    edge = b-a
    length2 = float(edge @ edge)
    if length2 <= 0:
        raise ValueError("Degenerate rectangle")
    t = np.clip(float((point-a) @ edge)/length2, 0., 1.)
    return float(np.linalg.norm(point - (a+t*edge)))


def planar_distance(a, b):
    edges = [(p[i],p[(i+1)%4]) for p in (a,b) for i in range(4)]
    axes = [np.array([-(q-p)[1], (q-p)[0]]) for p,q in edges]
    if any(np.linalg.norm(axis) <= 0 for axis in axes):
        raise ValueError("Degenerate rectangle")
    separated = any(max(a @ axis) < min(b @ axis) or max(b @ axis) < min(a @ axis) for axis in axes)
    if not separated:
        return 0.
    return min(point_edge_distance(point,p,q) for polygon, other in ((a,b),(b,a))
               for point in polygon for p,q in zip(other,np.roll(other,-1,axis=0),strict=True))


def distance(a, b):
    horizontal = planar_distance(rectangle(a), rectangle(b))
    vertical = max(0., abs(float(a[0][1]-b[0][1])) - float(a[1][1]+b[1][1]))
    return float(np.hypot(horizontal, vertical))


def measure(candidate):
    source = gate.source_blob()
    result = dict(schema="daedalus.gate_box_clearance.v1", source_sha256=gate.sha(source),
                  output_sha256=gate.sha(candidate), samples=SAMPLES)
    try:
        reference, actual = gate.read_scene(source), gate.read_scene(candidate)
        rows = []
        for i in range(SAMPLES):
            time = i/(SAMPLES-1)
            values = []
            for scene in (reference, actual):
                a,b = [gate.pose(scene[name], time) for name in gate.NAMES]
                values.append(distance(a,b)*1000)
            rows.append(dict(time_s=time, source_mm=values[0], output_mm=values[1]))
        worst = min(rows,key=lambda r:r["output_mm"])
        result.update(status="measured", rows=rows, minimum_output_mm=worst["output_mm"],
                      minimum_time_s=worst["time_s"], zero_distance_samples=sum(r["output_mm"] == 0 for r in rows),
                      max_distance_change_mm=max(abs(r["output_mm"]-r["source_mm"]) for r in rows))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    result["scope"] = ("Euclidean separation of oriented bounding boxes with world-Y rotation. "
                       "Intersecting boxes have distance zero. Mesh contact, penetration depth and "
                       "continuous clearance are unassessed.")
    return result


def review_web(receipt, candidate):
    gate.bind(receipt, candidate, "WEB")
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate))


def review_app(bundle, receipt, cloud, candidate, plan_as_of):
    result = gate.review_app(bundle, receipt, cloud, candidate, plan_as_of)
    if result["status"] == "declared_bound":
        result["measurement"] = measure(candidate)
    return result


def controls():
    return dict(schema="daedalus.gate_box_clearance_controls.v1", synthetic=True,
                identity=measure(gate.source_blob()), delayed=measure(build("late")),
                detached=measure(hinge.shifted_control()))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if not args.receipt:
        result = controls()
    else:
        receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
        if receipt.get("track") == "APP":
            if not all((args.bundle, args.cloud, args.plan_as_of)):
                p.error("APP requires bundle, cloud and plan-as-of")
            result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                                candidate, args.plan_as_of)
        else:
            result = review_web(receipt, candidate)
    print(json.dumps(result, indent=2, allow_nan=False))
