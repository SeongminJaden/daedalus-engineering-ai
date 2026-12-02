import pytest
import trimesh
from scripts.prepare_beta_asset import prepare
from scripts.collect_beta_result import collect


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
