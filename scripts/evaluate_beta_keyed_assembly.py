"""Measure one returned GLB against a frozen keyed-assembly part.

This is a bounded geometry screen, not a simulator, collision solver or
physical insertion test. The surface-distance value uses deterministic probes
and is not a certified Hausdorff bound.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import trimesh


ROOT = Path(__file__).resolve().parents[1]
CASE_RECORD = ROOT / "docs/physical_ai/geometry_pilot_004.json"
MAX_SAMPLES_PER_DIRECTION = 2048
MAX_TARGET_FACES = 10_000
QUERY_CHUNK_SIZE = 16


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _load_mesh(data: bytes, label: str) -> trimesh.Trimesh:
    scene = trimesh.load_scene(io.BytesIO(data), file_type="glb", process=False)
    for name, geometry in scene.geometry.items():
        if isinstance(geometry, trimesh.Trimesh) and not geometry.area > 0:
            raise ValueError(
                f"{label} geometry {name!r} has zero or invalid surface area. "
                "For Draco-compressed GLBs, verify that DracoPy can decode the mesh.")
    mesh = scene.to_mesh()
    if not isinstance(mesh, trimesh.Trimesh) or not len(mesh.faces):
        raise ValueError(f"{label} is not a nonempty triangle mesh")
    if not np.isfinite(mesh.vertices).all():
        raise ValueError(f"{label} has nonfinite vertex coordinates")
    return mesh


def _reference(case_record: Path, part: str) -> tuple[bytes, str, dict]:
    record = json.loads(case_record.read_text())
    package = case_record.parent / record["source_package"]
    package_data = package.read_bytes()
    if _sha256(package_data) != record["source_package_sha256"]:
        raise ValueError("Frozen keyed-assembly package digest mismatch")
    metadata = next(item for item in record["canonical_inputs"]
                    if item["part"] == part)
    with zipfile.ZipFile(io.BytesIO(package_data)) as archive:
        member = f"inputs/{part}.glb"
        data = archive.read(member)
    digest = _sha256(data)
    if digest != metadata["sha256"]:
        raise ValueError(f"Frozen {part} GLB digest mismatch")
    return data, digest, record


def _surface_samples(mesh: trimesh.Trimesh) -> np.ndarray:
    vertices = np.asarray(mesh.vertices, dtype=np.float64)
    triangles = np.asarray(mesh.triangles, dtype=np.float64)
    edges = np.asarray(mesh.edges_unique, dtype=np.int64)
    points = np.vstack((
        vertices,
        (vertices[edges[:, 0]] + vertices[edges[:, 1]]) / 2,
        triangles.mean(axis=1),
    ))
    if len(points) > MAX_SAMPLES_PER_DIRECTION:
        indices = np.linspace(
            0, len(points) - 1, MAX_SAMPLES_PER_DIRECTION, dtype=np.int64)
        points = points[indices]
    return points


def _closest_distances_to_triangles(
        points: np.ndarray, triangles: np.ndarray) -> np.ndarray:
    """Return exact point-to-triangle distances, with chunk-bounded arrays."""
    a, b, c = triangles[:, 0], triangles[:, 1], triangles[:, 2]
    edge_ab, edge_ac = b - a, c - a
    normal = np.cross(edge_ab, edge_ac)
    normal_sq = np.einsum("ij,ij->i", normal, normal)
    dot_ab_ab = np.einsum("ij,ij->i", edge_ab, edge_ab)
    dot_ab_ac = np.einsum("ij,ij->i", edge_ab, edge_ac)
    dot_ac_ac = np.einsum("ij,ij->i", edge_ac, edge_ac)
    denominator = dot_ab_ab * dot_ac_ac - dot_ab_ac * dot_ab_ac

    relative = points[:, None, :] - a[None, :, :]
    dot_relative_normal = np.einsum("pfi,fi->pf", relative, normal)
    dot_relative_ab = np.einsum("pfi,fi->pf", relative, edge_ab)
    dot_relative_ac = np.einsum("pfi,fi->pf", relative, edge_ac)
    safe_denominator = np.where(denominator > 0, denominator, 1.0)
    bary_b = (dot_ac_ac[None, :] * dot_relative_ab
              - dot_ab_ac[None, :] * dot_relative_ac) / safe_denominator
    bary_c = (dot_ab_ab[None, :] * dot_relative_ac
              - dot_ab_ac[None, :] * dot_relative_ab) / safe_denominator
    inside = ((denominator[None, :] > 0)
              & (bary_b >= 0) & (bary_c >= 0)
              & (bary_b + bary_c <= 1))
    safe_normal_sq = np.where(normal_sq > 0, normal_sq, 1.0)
    plane_distance_sq = dot_relative_normal ** 2 / safe_normal_sq[None, :]
    minimum_sq = np.where(inside, plane_distance_sq, np.inf)

    for start, end in ((a, b), (b, c), (c, a)):
        segment = end - start
        segment_sq = np.einsum("ij,ij->i", segment, segment)
        from_start = points[:, None, :] - start[None, :, :]
        projection = np.einsum("pfi,fi->pf", from_start, segment)
        safe_segment_sq = np.where(segment_sq > 0, segment_sq, 1.0)
        fraction = np.clip(projection / safe_segment_sq[None, :], 0, 1)
        residual = from_start - fraction[:, :, None] * segment[None, :, :]
        edge_distance_sq = np.einsum("pfi,pfi->pf", residual, residual)
        minimum_sq = np.minimum(minimum_sq, edge_distance_sq)

    return np.sqrt(np.min(minimum_sq, axis=1))


def _directed_surface_distances(
        source: trimesh.Trimesh, target: trimesh.Trimesh) -> np.ndarray:
    points = _surface_samples(source)
    triangles = np.asarray(target.triangles, dtype=np.float64)
    distances = np.empty(len(points), dtype=np.float64)
    for start in range(0, len(points), QUERY_CHUNK_SIZE):
        stop = min(start + QUERY_CHUNK_SIZE, len(points))
        distances[start:stop] = _closest_distances_to_triangles(
            points[start:stop], triangles)
    return distances * 1e6


def evaluate(part: str, candidate_path: Path,
             case_record: Path = CASE_RECORD) -> dict:
    reference_data, reference_sha, record = _reference(case_record, part)
    candidate_data = candidate_path.read_bytes()
    candidate_sha = _sha256(candidate_data)
    reference = _load_mesh(reference_data, "Reference")
    candidate = _load_mesh(candidate_data, "Candidate")
    reference_bytes, candidate_bytes = len(reference_data), len(candidate_data)

    report = {
        "schema_version": 1,
        "case_id": record["case_id"],
        "part": part,
        "evidence_level": "mesh_geometry_screen_only",
        "reference": {
            "sha256": reference_sha,
            "bytes": reference_bytes,
            "triangles": len(reference.faces),
            "watertight": bool(reference.is_watertight),
            "winding_consistent": bool(reference.is_winding_consistent),
            "volume_m3": abs(float(reference.volume)),
            "bounds_m": reference.bounds.tolist(),
        },
        "candidate": {
            "path": str(candidate_path),
            "sha256": candidate_sha,
            "bytes": candidate_bytes,
            "triangles": len(candidate.faces),
            "watertight": bool(candidate.is_watertight),
            "winding_consistent": bool(candidate.is_winding_consistent),
            "volume_m3": abs(float(candidate.volume)),
            "bounds_m": candidate.bounds.tolist(),
        },
        "identity_bytes": candidate_sha == reference_sha,
        "size_reduction_bytes": reference_bytes - candidate_bytes,
        "size_reduction_percent":
            100 * (reference_bytes - candidate_bytes) / reference_bytes,
        "triangle_reduction": len(reference.faces) - len(candidate.faces),
        "triangle_reduction_percent":
            100 * (len(reference.faces) - len(candidate.faces))
            / len(reference.faces),
        "bounds_delta_m": (candidate.bounds - reference.bounds).tolist(),
        "volume_change_percent": 100 * (
            abs(float(candidate.volume)) - abs(float(reference.volume)))
            / abs(float(reference.volume)),
        "surface_distance": {
            "status": "not_computed_face_limit",
            "max_target_faces": MAX_TARGET_FACES,
            "interpretation": (
                "Probe estimate only; not a certified Hausdorff bound or "
                "a task-success result."),
        },
        "smallest_positive_clearance_margin_um":
            record["protocol"]["minimum_positive_analytic_clearance_margin_um"],
        "simulation": False,
        "physical_validation": False,
    }

    if max(len(reference.faces), len(candidate.faces)) <= MAX_TARGET_FACES:
        ref_to_candidate = _directed_surface_distances(reference, candidate)
        candidate_to_ref = _directed_surface_distances(candidate, reference)
        maximum = float(max(ref_to_candidate.max(), candidate_to_ref.max()))
        report["surface_distance"] = {
            "status": "sampled",
            "samples_reference_to_candidate": len(ref_to_candidate),
            "samples_candidate_to_reference": len(candidate_to_ref),
            "max_um": maximum,
            "p95_um": float(max(
                np.percentile(ref_to_candidate, 95),
                np.percentile(candidate_to_ref, 95))),
            "p99_um": float(max(
                np.percentile(ref_to_candidate, 99),
                np.percentile(candidate_to_ref, 99))),
            "mean_um": float((ref_to_candidate.mean()
                              + candidate_to_ref.mean()) / 2),
            "exceeds_clearance_scale": maximum >= report[
                "smallest_positive_clearance_margin_um"],
            "interpretation": (
                "Deterministic vertex, edge-midpoint and face-centroid probes. "
                "Exceeding the margin flags a geometric change at task scale; "
                "falling below it does not prove preserved clearance."),
        }
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("part", choices=("shaft", "hub", "key"))
    parser.add_argument("candidate", type=Path,
                        help="one returned metre-scale GLB in the source frame")
    parser.add_argument("--case-record", type=Path, default=CASE_RECORD)
    args = parser.parse_args()
    print(json.dumps(evaluate(args.part, args.candidate, args.case_record),
                     indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
