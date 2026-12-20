import struct
from io import BytesIO

import pytest
import trimesh

from scripts.check_seam_pair import compare
from scripts.workcell_seam_precision import TARGET, fixture, merge, round_trip, variant


@pytest.fixture(scope="module")
def mesh():
    _, source, _ = fixture()
    return merge(trimesh.load_scene(BytesIO(variant(source, TARGET, 500, True)), file_type="glb", process=False))


@pytest.mark.parametrize("origin,status", [(0, "preserved"), (64, "distorted"), (4096, "collapsed")])
def test_exported_pairs(mesh, origin, status):
    control = round_trip(mesh, origin, 0)[0]
    candidate = round_trip(mesh, origin, 2)[0]
    assert compare(control, candidate)["status"] == status


def test_generator_change_cannot_mask_collapse(mesh):
    control = round_trip(mesh, 0, 0)[0]
    renamed = control.replace(b"trimesh", b"renamed")
    assert renamed != control and compare(control, renamed)["status"] == "collapsed"
    with pytest.raises(ValueError, match="Unknown control"):
        compare(renamed, control)


def test_off_target_change_and_nonfinite_patch(mesh):
    control = round_trip(mesh, 0, 0)[0]
    other = bytearray(control)
    other[-37] ^= 1
    with pytest.raises(ValueError, match="outside"):
        compare(control, other)
    other = bytearray(control)
    struct.pack_into("<f", other, -36, float("nan"))
    with pytest.raises(ValueError, match="finite"):
        compare(control, other)


def test_preflight_archive_and_cli(mesh, tmp_path, monkeypatch, capsys):
    import json
    import sys

    from scripts.check_seam_pair import ROOT, main
    from scripts.workcell_seam_precision import study

    report = study(preflight=True)
    assert report == json.loads((ROOT / "workcell-seam-preflight-v1.json").read_bytes())
    control, shifted = tmp_path / "control.glb", tmp_path / "shifted.glb"
    monkeypatch.setattr(sys, "argv", ["check_seam_pair", str(control), str(shifted)])
    for row in report["results"]:
        control.write_bytes(round_trip(mesh, row["x_origin_m"], 0)[0])
        shifted.write_bytes(round_trip(mesh, row["x_origin_m"], 2)[0])
        assert main() == int(row["status"] != "preserved")
        assert json.loads(capsys.readouterr().out) == row
