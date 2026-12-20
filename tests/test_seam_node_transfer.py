import json

import numpy as np
import pytest
import trimesh

from scripts.seam_node_transfer import ROOT, decode, encode, study
from scripts.workcell_seam_diagnostics import study as export


def test_serialized_nodes_preserve_registered_views(tmp_path):
    directory = tmp_path / "bundle"
    export(directory)
    result = study(directory)
    assert result == json.loads((ROOT / "workcell-seam-node-transfer-v1.json").read_bytes())
    assert len({f["sha256"] for c in result["cases"] for f in c["files"].values()}) == 18
    for c in result["cases"]:
        for mode in ("node", "flatten32"):
            rows = [r for r in c["results"] if r["mode"] == mode]
            assert len(rows) == 12
            if mode == "flatten32" and c["matrix"][0][-1] == 64:
                assert all(r["detected"] is None for r in rows)
            else:
                assert all(r["detected"] == r["file"].endswith("-2000nm.glb") for r in rows)


def test_wrong_node_translation_is_rejected():
    source = trimesh.creation.box()
    pose = np.eye(4)
    pose[0,3] = 8
    blob = encode(source, pose)
    pose[0,3] += 1e-6
    with pytest.raises(ValueError, match="matrix mismatch"):
        decode(blob, source, pose)
