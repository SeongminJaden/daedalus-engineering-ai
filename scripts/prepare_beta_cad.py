"""Generate one hollow-section CAD reference and preserve STEP-to-GLB lineage.

Reuses the existing hollow_rect exporter; this is not the thirteen-family
engine, a physics test, or an AeroPyle run. All dimensions are explicit SI.
"""
from __future__ import annotations

import argparse
import importlib.metadata
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from geometry.cad_export.hollow_rect import export_step, import_step, solid_volume_m3
from geometry.cad_export.kernel import require_kernel
from geometry.cad_export.mesh_fallback import export_stl
from scripts.prepare_beta_asset import prepare, sha256


def generate(output: Path, *, length: float, width: float, height: float,
             wall: float, tolerance_mm: float = 0.01) -> dict:
    values = (length, width, height, wall, tolerance_mm)
    if not all(math.isfinite(v) and v > 0 for v in values):
        raise ValueError('Dimensions and tessellation tolerance must be positive and finite')
    if 2 * wall >= min(width, height):
        raise ValueError('Wall thickness leaves no cavity')
    kernel = require_kernel()
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    params = dict(length_m=length, outer_width_m=width,
                  outer_height_m=height, wall_thickness_m=wall)
    (output / 'parameters.json').write_text(json.dumps(params, sort_keys=True, indent=2) + '\n')
    try:
        step = output / 'source.step'
        report = export_step(**params, path=step, kernel=kernel)
        imported = import_step(step, kernel)
        volume = solid_volume_m3(imported, kernel)
        expected = report.analytic_volume_m3
        if abs(volume / expected - 1) > 1e-6:
            raise ValueError('STEP round-trip volume mismatch')
        stl = export_stl(imported, output / 'tessellated.stl', kernel,
                         tolerance=tolerance_mm, angular_tolerance=0.1)
        source_id = 'hollow_rect_' + sha256(output / 'parameters.json')[:16]
        bundle = prepare(stl, output / 'bundle', unit='mm', up_axis='y',
                         licence='Apache-2.0', source_id=source_id)
        mesh_error = abs(bundle['signed_volume_m3'] / expected - 1)
        if mesh_error > 1e-5:
            raise ValueError('Planar hollow-section tessellation volume mismatch')
        lineage = {
            'schema_version': 1, 'source_id': source_id, 'family': 'hollow_rect',
            'parameters_m': params, 'step_sha256': sha256(step),
            'stl_sha256': sha256(stl), 'glb_sha256': bundle['glb_sha256'],
            'tessellation_linear_tolerance_mm': tolerance_mm,
            'tessellation_angular_tolerance_rad': 0.1,
            'kernel': kernel.name, 'kernel_version': importlib.metadata.version(kernel.name),
            'analytic_volume_m3': expected, 'step_volume_m3': volume,
            'glb_volume_relative_error': mesh_error,
            'evidence': 'GEOMETRY_ROUNDTRIP_ONLY',
            'tool_sha256': sha256(Path(__file__)),
            'generator_sha256': sha256(ROOT / 'geometry/cad_export/hollow_rect.py'),
            'aeropyle_tested': False, 'physical_validation': False,
        }
        (output / 'lineage.json').write_text(json.dumps(lineage, indent=2) + '\n')
        return lineage
    except Exception as exc:
        (output / 'failure.json').write_text(json.dumps({'error': str(exc)}) + '\n')
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    for name in ('length', 'width', 'height', 'wall'):
        parser.add_argument('--' + name, type=float, required=True, help='metres')
    parser.add_argument('--tolerance-mm', type=float, default=.01)
    args = parser.parse_args()
    print(json.dumps(generate(**vars(args)), indent=2))


if __name__ == '__main__':
    main()
