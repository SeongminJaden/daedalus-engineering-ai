"""Package a single STL as a metre-scale, Y-up GLB with provenance.

This is geometry preparation, not optimization or physical validation. STL
contains no textures. Source units and up axis must be supplied explicitly.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import platform
import shutil
from pathlib import Path

import numpy as np
import trimesh


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(source: Path, output: Path, *, unit: str, up_axis: str,
            licence: str, source_id: str) -> dict:
    source, output = Path(source), Path(output)
    if source.suffix.lower() != '.stl':
        raise ValueError('Only single-mesh STL inputs are supported in this stage')
    if unit not in {'m', 'mm'} or up_axis not in {'y', 'z'}:
        raise ValueError('Explicit m/mm units and y/z up axis are required')
    if not licence.strip() or not source_id.strip():
        raise ValueError('A source identity and licence declaration are required')
    mesh = trimesh.load_mesh(source, process=False)
    if not isinstance(mesh, trimesh.Trimesh) or not len(mesh.faces):
        raise ValueError('A nonempty triangle mesh is required')
    if not np.isfinite(mesh.vertices).all():
        raise ValueError('Nonfinite vertex coordinates')
    mesh.merge_vertices()  # STL stores independent vertices per triangle.
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.volume <= 0:
        raise ValueError('Expected a closed, consistently oriented positive-volume solid')
    scale = {'m': 1.0, 'mm': 0.001}[unit]
    transform = np.eye(4)
    if up_axis == 'z':
        transform[:3, :3] = [[1, 0, 0], [0, 0, 1], [0, -1, 0]]
    transform[:3, :3] *= scale
    mesh.apply_transform(transform)
    # Reject unsafe reuse; interrupted runs retain a directory for inspection.
    output.mkdir(parents=True, exist_ok=False)
    try:
        saved_source = output / 'source.stl'
        shutil.copyfile(source, saved_source)
        glb = output / 'visual.glb'
        glb.write_bytes(trimesh.exchange.gltf.export_glb(trimesh.Scene(mesh)))
        loaded = trimesh.load_scene(glb, process=False).to_mesh()
        if len(loaded.faces) != len(mesh.faces):
            raise ValueError('GLB round-trip changed triangle count')
        if not np.allclose(loaded.bounds, mesh.bounds, rtol=1e-6, atol=1e-8):
            raise ValueError('GLB round-trip changed bounds beyond float32 tolerance')
        if not np.isclose(loaded.volume, mesh.volume, rtol=1e-5, atol=1e-15):
            raise ValueError('GLB round-trip changed signed volume')
        manifest = {
            'schema_version': 1, 'source_id': source_id,
            'licence_declared_by_operator': licence,
            'evidence': 'GEOMETRY_ROUNDTRIP_ONLY',
            'source_sha256': sha256(saved_source), 'glb_sha256': sha256(glb),
            'source_unit': unit, 'source_up_axis': up_axis,
            'output_unit': 'm', 'output_up_axis': 'y',
            'source_to_output': transform.tolist(),
            'triangles': len(mesh.faces), 'bounds_m': loaded.bounds.tolist(),
            'signed_volume_m3': float(loaded.volume),
            'source_bytes': saved_source.stat().st_size, 'glb_bytes': glb.stat().st_size,
            'textures': False, 'collision_validated': False,
            'aeropyle_tested': False, 'physical_validation': False,
            'environment': {'os': platform.system(), 'architecture': platform.machine(),
                            'python': platform.python_version(),
                            **{p: importlib.metadata.version(p) for p in ('numpy', 'trimesh')}},
            'tool_sha256': sha256(Path(__file__)),
        }
        (output / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
        return manifest
    except Exception as exc:
        (output / 'failure.json').write_text(json.dumps({'error': str(exc)}) + '\n')
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--unit', choices=('m', 'mm'), required=True)
    parser.add_argument('--up-axis', choices=('y', 'z'), required=True)
    parser.add_argument('--licence', required=True)
    parser.add_argument('--source-id', required=True)
    args = parser.parse_args()
    result = prepare(args.source, args.output, unit=args.unit, up_axis=args.up_axis,
                     licence=args.licence, source_id=args.source_id)
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
