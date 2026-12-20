from itertools import product
import json
from pathlib import Path

import numpy as np
import pytest

from projects.manipulator.embodiment_riser_bracket_inertia import GRAVITY, blank, study


def test_inertia_by_tensor_product_quadrature():
    row = blank(.022, .002, .014, .018, -.003)
    c = np.array(row["center_tool_m"])
    tensor = np.zeros((3, 3))
    for directions in product((-1, 1), repeat=3):
        pos = c + np.array(directions) * np.array(row["size_tool_xyz_m"]) / (2 * np.sqrt(3))
        tensor += row["mass_kg"] / 8 * (np.dot(pos, pos)*np.eye(3) - np.outer(pos, pos))
    np.testing.assert_allclose(tensor, row["inertia_at_tool_origin_kg_m2"], atol=1e-21)
    direction = np.cross(c, [0, 0, 1])
    torque = np.cross(c, row["mass_kg"]*GRAVITY*direction/np.linalg.norm(direction))
    assert np.linalg.norm(torque) == pytest.approx(row["maximum_gravity_moment_at_tool_origin_nm"])


def test_archive_lengths_mass_and_bounds():
    record = study()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-riser-bracket-inertia-v1.json"
    assert json.loads(archive.read_text()) == record
    cases = record["cases"]
    assert cases["nominal"]["mass_kg"] == pytest.approx(.0016632)
    assert [cases[k]["size_tool_xyz_m"][0] for k in (
        "short_setting_blank", "manufactured_short", "nominal", "manufactured_long", "long_setting_blank"
    )] == pytest.approx([.02175, .0219, .022, .0221, .02225])
    assert record["largest_tested_blank_at_worst_lateral_offset"]["maximum_gravity_moment_at_tool_origin_nm"] > max(
        v["maximum_gravity_moment_at_tool_origin_nm"] for v in cases.values())
    with pytest.raises(ValueError):
        blank(.022, 0, .014, .018, 0)
