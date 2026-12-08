from types import SimpleNamespace

import numpy as np
import pytest
import trimesh
from scripts.prepare_beta_asset import prepare
from scripts.collect_beta_result import collect, edges_are_paired


def bundle(tmp_path):
    source = tmp_path / 'source.stl'
    trimesh.creation.box(extents=[10, 20, 30]).export(source)
    target = tmp_path / 'bundle'
    prepare(source, target, unit='mm', up_axis='y', licence='Apache-2.0', source_id='control')
    return target


def test_null_control_records_no_improvement(tmp_path):
    source = bundle(tmp_path)
    result = collect(source, source / 'visual.glb', tmp_path / 'report',
                     job_id='null-control', tool='identity', version='1')
    assert result['byte_reduction_fraction'] == 0
    assert result['source_glb_sha256'] == result['result_glb_sha256']
    assert result['source_triangles'] == result['result_triangles'] == 12
    assert result['fidelity_evaluated'] is False
    assert result['runtime_measured'] is False


def test_modified_source_refused(tmp_path):
    source = bundle(tmp_path)
    with (source / 'visual.glb').open('ab') as stream:
        stream.write(b'changed')
    with pytest.raises(ValueError, match='manifest'):
        collect(source, source / 'visual.glb', tmp_path / 'report',
                job_id='tampered', tool='identity', version='1')
    assert not (tmp_path / 'report').exists()


def test_result_reuse_refused(tmp_path):
    source = bundle(tmp_path)
    output = tmp_path / 'report'
    collect(source, source / 'visual.glb', output, job_id='first', tool='identity', version='1')
    old = (output / 'report.json').read_bytes()
    with pytest.raises(FileExistsError):
        collect(source, source / 'visual.glb', output, job_id='second', tool='identity', version='1')
    assert (output / 'report.json').read_bytes() == old


def test_malformed_result_preserved(tmp_path):
    import hashlib
    import json

    source = bundle(tmp_path)
    bad = tmp_path / 'truncated.glb'
    payload = (source / 'visual.glb').read_bytes()[:8]
    bad.write_bytes(payload)
    output = tmp_path / 'report'
    with pytest.raises(Exception):
        collect(source, bad, output, job_id='truncated', tool='control', version='1')
    failure = json.loads((output / 'failure.json').read_text())
    assert failure['stage'] == 'parse_result'
    assert failure['job_id'] == 'truncated'
    assert failure['result_glb_sha256'] == hashlib.sha256(payload).hexdigest()
    assert (output / 'result.glb').read_bytes() == payload
    assert (output / 'source_manifest.json').read_bytes() == (source / 'manifest.json').read_bytes()
    assert not (output / 'report.json').exists()


@pytest.mark.parametrize(("faces", "expected"), [
    ([[0, 1, 2]], False),
    ([[0, 1, 2], [2, 1, 3]], False),
    ([[0, 1, 2], [0, 1, 2]], True),
    ([[0, 1, 2]] * 4, False),
    ([[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]], True),
])
def test_packed_edge_incidence(faces, expected):
    mesh = trimesh.Trimesh(vertices=np.eye(4, 3), faces=faces, process=False)
    assert edges_are_paired(mesh) is expected
    assert edges_are_paired(mesh) == mesh.is_watertight


@pytest.mark.parametrize("faces", [[], [[-1, 1, 2]], [[0, 1, 2**32]]])
@pytest.mark.parametrize("library_result", [False, True])
def test_edge_fallback_preserves_library_result(faces, library_result):
    mesh = SimpleNamespace(faces=np.asarray(faces, dtype=np.int64).reshape(-1, 3),
                           is_watertight=library_result)
    assert edges_are_paired(mesh) is library_result
