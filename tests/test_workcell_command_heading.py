import math

import numpy as np
import pytest

from scripts.workcell_command_heading import json, rotate, study, travel, worst_angle


def test_interior_alignment_and_clipped_angle():
    offset = np.array([-1., 0.])
    normals = np.array([[math.cos(.3), math.sin(.3)]])
    assert worst_angle(offset, .5, normals, np.ones(1), .4) == pytest.approx(.3)
    assert worst_angle(offset, .5, normals, np.ones(1), .1) == pytest.approx(.1)
    with pytest.raises(ValueError):
        worst_angle(offset*0, .5, normals, np.ones(1), .1)


def test_arc_minimum_against_dense_samples():
    angles = np.arange(7)*2*math.pi/7
    normals = np.column_stack((np.cos(angles), np.sin(angles)))
    support = np.linspace(.9, 1.1, 7)
    for angle in (-3.1, -.6, 1.9):
        offset = rotate(np.array([1., 0.]), angle)
        bound = 1.2
        result = worst_angle(offset, .85, normals, support, bound)
        def slack(a):
            return min(support - normals @ (offset + .85*rotate(-offset,a)))
        sampled = min(slack(a) for a in np.linspace(-bound, bound, 2001))
        assert -1e-12 <= sampled - slack(result) < 1e-6


def test_job_400_heading_replay():
    d = study()
    assert d == json.loads((travel.ROOT / "workcell-command-heading-400.json").read_bytes())
    assert [r["blocked"] for r in d["summary"]] == [0, 1, 16]
    assert len({(r["name"], r["bound_deg"]) for r in d["rows"]}) == 108
    for r in d["rows"]:
        assert abs(r["worst_deg"]) <= r["bound_deg"] + 1e-12
        assert (r["first_contact_mm"] is None) == (r["slack_um"] > 0)
