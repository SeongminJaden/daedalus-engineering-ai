"""Collect a manually obtained optimizer GLB with an immutable source link.

Reports representation statistics only; bounds and counts are not a fidelity
metric. No upload, optimization, performance timing or task success is inferred.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import io
from pathlib import Path

import numpy as np
import trimesh


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def edges_are_paired(mesh):
    """Return whether every undirected edge occurs exactly twice."""
    faces = mesh.faces
    if not len(faces) or faces.min() < 0 or faces.max() > np.iinfo(np.uint32).max:
        return bool(mesh.is_watertight)
    if len(faces) % 2:
        return False
    keys = np.empty(3 * len(faces), dtype=np.uint64)
    for column in range(3):
        a, b = faces[:, column], faces[:, (column + 1) % 3]
        low = np.minimum(a, b).astype(np.uint64)
        high = np.maximum(a, b).astype(np.uint64)
        keys[column::3] = (low << 32) | high
    keys.sort()
    # Consecutive pairs must match, and neighboring pairs must be distinct.
    return bool(np.all(keys[::2] == keys[1::2]) and np.all(keys[1:-1:2] != keys[2::2]))


def collect(bundle: Path, result: Path, output: Path, *, job_id: str,
            tool: str, version: str) -> dict:
    bundle, result, output = map(Path, (bundle, result, output))
    if not all(x.strip() for x in (job_id, tool, version)):
        raise ValueError('Job ID, tool and version are required')
    if result.suffix.lower() != '.glb':
        raise ValueError('Only GLB results are supported')
    manifest_path = bundle / 'manifest.json'
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    source = bundle / 'visual.glb'
    if manifest.get('glb_sha256') != digest(source):
        raise ValueError('Source GLB does not match its manifest')
    if manifest.get('output_unit') != 'm' or manifest.get('output_up_axis') != 'y':
        raise ValueError('Source bundle must declare metre units and Y-up')
    source_mesh = trimesh.load_scene(source, process=False).to_mesh()
    source_triangles = len(source_mesh.faces)
    source_bounds = source_mesh.bounds.tolist()
    del source_mesh
    # Capture the exact bytes subsequently parsed and stored, avoiding a changing
    # result file producing metadata for a different artifact.
    payload = result.read_bytes()
    report = {
        'schema_version': 1, 'job_id': job_id, 'tool': tool, 'tool_version': version,
        'source_id': manifest['source_id'],
        'source_manifest_sha256': hashlib.sha256(manifest_bytes).hexdigest(),
        'source_glb_sha256': manifest['glb_sha256'],
        'result_glb_sha256': hashlib.sha256(payload).hexdigest(),
        'source_bytes': source.stat().st_size, 'result_bytes': len(payload),
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / 'result.glb').write_bytes(payload)
    (output / 'source_manifest.json').write_bytes(manifest_bytes)
    try:
        mesh = trimesh.load_scene(io.BytesIO(payload), file_type='glb', process=False).to_mesh()
        del payload
        if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
            raise ValueError('Result must contain finite, nonempty triangle geometry')
    except Exception as exc:
        failure = dict(report, stage='parse_result', error_type=type(exc).__name__, error=str(exc))
        (output / 'failure.json').write_text(json.dumps(failure, indent=2) + '\n')
        raise
    report.update({
        'byte_reduction_fraction': 1 - report['result_bytes'] / report['source_bytes'],
        'source_triangles': source_triangles, 'result_triangles': len(mesh.faces),
        'source_bounds_m': source_bounds, 'result_bounds_m': mesh.bounds.tolist(),
        'result_watertight': edges_are_paired(mesh),
        'fidelity_evaluated': False, 'task_success_evaluated': False,
        'runtime_measured': False, 'physical_validation': False,
        'provenance_note': 'Tool/version/job ID supplied by operator; not service-verified',
    })
    (output / 'report.json').write_text(json.dumps(report, indent=2) + '\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('bundle', type=Path)
    parser.add_argument('result', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--job-id', required=True)
    parser.add_argument('--tool', required=True)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    print(json.dumps(collect(args.bundle, args.result, args.output,
                             job_id=args.job_id, tool=args.tool, version=args.version), indent=2))


if __name__ == '__main__':
    main()
