"""Screen moving workcell bounds against stationary scene geometry."""
import argparse
import copy
import io
import itertools
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts import measure_gate_box_clearance as boxes
from scripts import review_workcell_gate_return as gate
from scripts.prepare_animated_slide import parse, encode

SAMPLES = 201
MARGIN_M = 0.020
EXPECTED = {("transfer-gate", "transfer-pivot"), ("transfer-pallet", "transfer-deck")}


def stationary_bounds(blob):
    # read_scene checks for unsupported resources and additional animations.
    gate.read_scene(blob)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    result = {}
    corners = np.array(list(itertools.product([0, 1], repeat=3)))
    for name in sorted(scene.graph.nodes_geometry):
        if name in gate.NAMES:
            continue
        transform, geometry = scene.graph[name]
        bounds = scene.geometry[geometry].bounds
        if bounds is None or not np.isfinite(bounds).all():
            raise ValueError("Invalid stationary geometry")
        local = bounds[0] + corners * (bounds[1] - bounds[0])
        world = trimesh.transform_points(local, transform)
        lo, hi = world.min(axis=0), world.max(axis=0)
        if np.any(hi[[0, 2]] <= lo[[0, 2]]) or hi[1] < lo[1]:
            raise ValueError("Degenerate stationary bounds")
        result[name] = ((lo + hi) / 2, (hi - lo) / 2, np.eye(3), (lo + hi) / 2)
    if not all(name in result for _, name in EXPECTED):
        raise ValueError("Missing expected contact geometry")
    return result


def measure(candidate):
    result = dict(schema="daedalus.gate_scene_obstructions.v1",
                  source_sha256=gate.sha(gate.source_blob()), output_sha256=gate.sha(candidate),
                  samples=SAMPLES, margin_mm=MARGIN_M * 1000,
                  scope="Sampled moving oriented bounds against stationary world AABBs. "
                        "Zero distance indicates possible bounds overlap only. "
                        "Mesh contact, penetration and continuous motion are unassessed.")
    try:
        moving = gate.read_scene(candidate)
        fixed = stationary_bounds(candidate)
        reference = stationary_bounds(gate.source_blob())
        common = set(reference) & set(fixed)
        moved = sorted(n for n in common if max(
            float(np.max(np.abs(reference[n][i] - fixed[n][i]))) for i in (0, 1)) > 0.0001)
        result["stationary_bounds_comparison"] = dict(
            missing=sorted(set(reference) - set(fixed)),
            added=sorted(set(fixed) - set(reference)), moved_or_resized=moved,
            tolerance_mm=0.1)
        names = list(fixed)
        centers = np.array([fixed[n][0] for n in names])
        halves = np.array([fixed[n][1] for n in names])
        pairs = {}
        for tick in range(SAMPLES):
            time = tick / (SAMPLES - 1)
            for name in gate.NAMES:
                pose = gate.pose(moving[name], time)
                extent = np.abs(pose[2]) @ pose[1]
                gaps = np.maximum(np.abs(centers - pose[0]) - halves - extent, 0)
                # AABB distance is a lower bound, so this cannot discard a near pair.
                near = np.flatnonzero(np.linalg.norm(gaps, axis=1) <= MARGIN_M)
                for index in near:
                    other = names[index]
                    distance = boxes.distance(pose, fixed[other])
                    if distance > MARGIN_M:
                        continue
                    key = (name, other)
                    row = pairs.setdefault(key, dict(moving=name, stationary=other,
                        expected_contact=key in EXPECTED, near_samples=0, zero_samples=0,
                        minimum_mm=float("inf"), minimum_time_s=None))
                    row["near_samples"] += 1
                    row["zero_samples"] += int(distance <= 1e-10)
                    if distance * 1000 < row["minimum_mm"]:
                        row.update(minimum_mm=distance * 1000, minimum_time_s=time)
        rows = [pairs[key] for key in sorted(pairs)]
        result.update(status="measured", stationary_nodes=len(fixed), pairs=rows,
                      unexpected_pairs=sum(not row["expected_contact"] for row in rows),
                      unexpected_zero_pairs=sum(not row["expected_contact"] and row["zero_samples"] > 0
                                                for row in rows))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def obstruction_control():
    source = gate.source_blob()
    doc, binary = parse(source)
    pivot, = [n for n in doc["nodes"] if n.get("name") == "transfer-pivot"]
    gate_pose = gate.pose(gate.read_scene(source)["transfer-gate"], 0.5)
    node = copy.deepcopy(pivot)
    node.update(name="synthetic-obstruction", translation=gate_pose[0].tolist())
    doc["scenes"][doc.get("scene", 0)]["nodes"].append(len(doc["nodes"]))
    doc["nodes"].append(node)
    return encode(doc, binary)


def review_web(receipt, candidate):
    gate.bind(receipt, candidate, "WEB")
    return dict(track="WEB", run_id=receipt["run_id"], service_provenance_verified=False,
                measurement=measure(candidate))


def review_app(bundle, receipt, cloud, candidate, plan_as_of):
    result = gate.review_app(bundle, receipt, cloud, candidate, plan_as_of)
    if result["status"] == "declared_bound":
        result["measurement"] = measure(candidate)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--bundle", type=Path)
    parser.add_argument("--cloud", type=Path)
    parser.add_argument("--plan-as-of")
    args = parser.parse_args()
    if not args.receipt and not args.candidate:
        print(json.dumps(dict(schema="daedalus.gate_scene_obstruction_controls.v1", synthetic=True,
                              identity=measure(gate.source_blob()), obstruction=measure(obstruction_control())),
                         indent=2, allow_nan=False))
        raise SystemExit(0)
    if not args.receipt or not args.candidate:
        parser.error("Provide both receipt and candidate")
    receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
    if receipt.get("track") == "APP":
        if not all((args.bundle, args.cloud, args.plan_as_of)):
            parser.error("APP requires bundle, cloud and plan-as-of")
        result = review_app(json.loads(args.bundle.read_bytes()), receipt, args.cloud.read_bytes(),
                            candidate, args.plan_as_of)
    else:
        result = review_web(receipt, candidate)
    print(json.dumps(result, indent=2, allow_nan=False))
