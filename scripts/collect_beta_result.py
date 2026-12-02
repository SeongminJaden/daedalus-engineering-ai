"""Collect a manually obtained optimizer GLB with an immutable source link.

Reports representation statistics only; bounds and counts are not a fidelity
metric. No upload, optimization, performance timing or task success is inferred.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

import numpy as np
import trimesh


def digest(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def collect(bundle: Path, result: Path, output: Path, *, job_id: str,
            tool: str, version: str) -> dict:
    bundle, result, output = map(Path, (bundle, result, output))
    if not all(x.strip() for x in (job_id, tool, version)):
        raise ValueError('Job ID, tool and version are required')
    if result.suffix.lower() != '.glb':
        raise ValueError('Only GLB results are supported')
    manifest_path = bundle / 'manifest.json'
    manifest = json.loads(manifest_path.read_text())
    source = bundle / 'visual.glb'
    if manifest.get('glb_sha256') != digest(source):
        raise ValueError('Source GLB does not match its manifest')
    if manifest.get('output_unit') != 'm' or manifest.get('output_up_axis') != 'y':
        raise ValueError('Source bundle must declare metre units and Y-up')
    source_mesh = trimesh.load_scene(source, process=False).to_mesh()
    # Capture the exact bytes subsequently parsed and stored, avoiding a changing
    # result file producing metadata for a different artifact.
    payload = result.read_bytes()
    import io
    mesh = trimesh.load_scene(io.BytesIO(payload), file_type='glb', process=False).to_mesh()
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError('Result must contain finite, nonempty triangle geometry')
    report = {
        'schema_version': 1, 'job_id': job_id, 'tool': tool, 'tool_version': version,
        'source_id': manifest['source_id'],
        'source_manifest_sha256': digest(manifest_path),
        'source_glb_sha256': manifest['glb_sha256'],
        'result_glb_sha256': hashlib.sha256(payload).hexdigest(),
        'source_bytes': source.stat().st_size, 'result_bytes': len(payload),
        'byte_reduction_fraction': 1 - len(payload) / source.stat().st_size,
        'source_triangles': len(source_mesh.faces), 'result_triangles': len(mesh.faces),
        'source_bounds_m': source_mesh.bounds.tolist(), 'result_bounds_m': mesh.bounds.tolist(),
        'result_watertight': bool(mesh.is_watertight),
        'fidelity_evaluated': False, 'task_success_evaluated': False,
        'runtime_measured': False, 'physical_validation': False,
        'provenance_note': 'Tool/version/job ID supplied by operator; not service-verified',
    }
    output.mkdir(parents=True, exist_ok=False)
    (output / 'result.glb').write_bytes(payload)
    shutil.copyfile(manifest_path, output / 'source_manifest.json')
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
