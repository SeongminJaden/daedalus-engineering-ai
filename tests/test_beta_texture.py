import json
from pathlib import Path
import subprocess
import sys

import trimesh

from scripts.prepare_beta_texture import generate


ROOT = Path(__file__).resolve().parents[1]


def test_paired_cli_retains_unobserved_positions(tmp_path):
    bundle = tmp_path / "source"
    generate(bundle)
    source = bundle / "visual.glb"
    mesh = trimesh.load_scene(source, process=False).to_mesh()
    mesh.update_faces([0])
    candidate = tmp_path / "half.glb"
    mesh.export(candidate)

    manifest = ROOT / "docs/physical_ai/texture_probes_001.json"
    inputs = json.loads(manifest.read_text())
    manifest = tmp_path / "measurement.json"
    inputs["source_sha256"] = json.loads((bundle / "manifest.json").read_text())["glb_sha256"]
    manifest.write_text(json.dumps(inputs))
    command = [
        sys.executable, str(ROOT / "scripts/evaluate_beta_texture.py"),
        str(manifest), str(candidate), "--reference", str(source),
    ]
    report = json.loads(subprocess.check_output(command, timeout=20))

    assert report["requested_probes"] == 4
    assert report["paired_probes"] == 2
    assert [p["position_m"] for p in report["probes"]] == inputs["positions_m"]
    assert [p["source"]["rgb"] for p in report["probes"]] == inputs["expected_rgb"]
    measured, missing = report["probes"][:2], report["probes"][2:]
    assert all(p["delta_rgb"] == [0, 0, 0] for p in measured)
    for probe in missing:
        assert probe["candidate"]["status"] == "no_unique_interior_hit"
        assert probe["candidate"]["hits"] == 0
        assert "delta_rgb" not in probe

    inputs["source_sha256"] = "0" * 64
    manifest.write_text(json.dumps(inputs))
    refused = subprocess.run(command, capture_output=True, text=True, timeout=20)
    assert refused.returncode != 0
    assert not refused.stdout
    assert "Reference GLB hash differs" in refused.stderr
