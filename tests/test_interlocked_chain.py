from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_interlocked_chain import build, inspect


def test_source_and_open_shell_control(tmp_path):
    source = Path(__file__).resolve().parents[1]/"docs/physical_ai/interlocked-chain-001.glb"
    assert source.read_bytes()==build()
    result = inspect(source)
    assert result["faces"]==73728 and len(result["shells"])==12
    for i, part in enumerate(result["shells"]):
        assert part["closed"] and part["oriented"] and part["euler"]==0
        np.testing.assert_allclose(part["center_mm"],[25.6*i,0,0],atol=.0001)
    mesh = trimesh.load_scene(source,process=False).to_mesh()
    mesh.update_faces(np.arange(1,len(mesh.faces)))
    damaged = tmp_path/"open.glb"
    mesh.export(damaged)
    assert sum(not s["closed"] for s in inspect(damaged)["shells"])==1
