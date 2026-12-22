import hashlib
import json

import pytest

from projects.manipulator import embodiment_heldout_forearm_cad as cad


def test_frontier_stock_round_trip_and_archived_artifact(tmp_path):
    generated = cad.export(tmp_path)
    archived = json.loads((cad.OUTPUT / "manifest.json").read_bytes())
    for directory, record in [(tmp_path, generated), (cad.OUTPUT, archived)]:
        step = directory / record["step_file"]
        assert hashlib.sha256(step.read_bytes()).hexdigest() == record["step_sha256"]
        section = {k:record[k] for k in ("outer_width_m", "outer_height_m", "wall_thickness_m")}
        check = cad.verify(step, record["length_m"], section, 2700, record["readback"]["archived_mass_kg"],
                           cad.require_kernel())
        assert check == record["readback"]
        assert check["bounds_m"][0] == pytest.approx([0, -.035, -.025], abs=1e-10)
        assert check["bounds_m"][1] == pytest.approx([.18546153846153846, .035, .025], abs=1e-10)
        assert check["mass_kg"] == pytest.approx(.2323462153846156, abs=1e-12)
        shape = cad.import_step(step)
        # Both end faces have an outer loop and a through-opening.
        assert sum(len(face.wires()) == 2 for face in shape.faces()) == 2
    assert {k:v for k,v in generated.items() if k != "step_sha256"} == {
        k:v for k,v in archived.items() if k != "step_sha256"}


def test_reimport_rejects_mismatched_mass():
    section = dict(outer_width_m=.05, outer_height_m=.07, wall_thickness_m=.002)
    with pytest.raises(ValueError, match="mass disagrees"):
        cad.verify(cad.OUTPUT / "forearm.step", .18546153846153846, section, 2700, .23, cad.require_kernel())
