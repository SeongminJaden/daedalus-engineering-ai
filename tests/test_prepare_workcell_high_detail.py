import hashlib
import json

import numpy as np
import trimesh
import pytest

from scripts.prepare_workcell_high_detail import build


def test_high_detail_round_trip_and_selective_change(tmp_path):
    source = tmp_path / 'source.glb'
    # Use the pinned study input to verify exact provenance.
    from pathlib import Path
    source.write_bytes(Path('docs/physical_ai/complex-workcell-001.glb').read_bytes())
    out = tmp_path / 'out'
    record = build(source, out)
    assert record == json.loads((out / 'complex-workcell-002.manifest.json').read_text())
    payload = (out / record['file']).read_bytes()
    assert hashlib.sha256(payload).hexdigest() == record['sha256']
    original = trimesh.load_scene(source, process=False)
    high = trimesh.load_scene(out / record['file'], process=False)
    assert set(original.graph.nodes_geometry) == set(high.graph.nodes_geometry)
    changed = {n for n in original.graph.nodes_geometry
               if len(original.geometry[original.graph[n][1]].faces) != len(high.geometry[high.graph[n][1]].faces)}
    assert changed == {n for n in original.graph.nodes_geometry if n.startswith('bushing-')}
    assert record['triangles_after'] > record['triangles_before']
    assert record['triangles_after'] == record['triangles_before'] + 36 * 3 * record['source_faces_per_bushing'][0]


def test_unregistered_source_is_rejected(tmp_path):
    source = tmp_path / 'not-the-source.glb'
    source.write_bytes(b'not a registered scene')
    with pytest.raises(ValueError, match='does not match'):
        build(source, tmp_path / 'out')
    assert not (tmp_path / 'out').exists()
