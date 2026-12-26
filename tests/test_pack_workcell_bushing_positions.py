import numpy as np
import pytest

from scripts import pack_workcell_bushing_positions as study
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.prepare_animated_slide import parse


def test_packed_positions_load_in_independent_scene_reader():
    source, _ = study.build()
    packed, report = study.pack(source)
    doc, _ = parse(packed)
    assert doc["extensionsRequired"] == ["KHR_mesh_quantization"]
    assert report["bytes_saved"] == 882036
    a, b = load(source), load(packed)
    peak = 0.
    for node in sorted(n for n in a.graph.nodes_geometry if n.startswith("bushing-")):
        x, y = mesh_at(a, node), mesh_at(b, node)
        assert np.array_equal(x.faces, y.faces)
        peak = max(peak, float(np.linalg.norm(x.vertices-y.vertices, axis=1).max()) * 1e6)
    assert peak == pytest.approx(report["max_position_error_um"], abs=1e-6)


def test_decoded_quality_and_identity_guards():
    result = study.audit()
    assert result["decoded_quality"]["gates"] == dict(motion=True, geometry=True, camera="pass")
    assert result["decoded_quality"]["motion_geometry"]["geometry"]["changed_sign"] == 0
    source, _ = study.build()
    packed, _ = study.pack(source)
    with pytest.raises(ValueError, match="pinned"):
        study.pack(source + b"x")
    with pytest.raises(ValueError, match="registered packed"):
        study.decode_for_review(source, packed + b"x")
