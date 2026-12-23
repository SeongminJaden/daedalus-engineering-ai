import json
from pathlib import Path

import numpy as np
import pytest
from core.assembly import gravity_vector
from projects.manipulator import embodiment_support_footprint as screen

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-support-footprint-v1.json"


def test_triangle_reactions_and_no_footprint():
    triangle = [[0,0],[2,0],[0,2]]
    mass = 5.
    for pos, expected in [([.4,2.,.4],"inside"),([1.,2.,1.],"boundary"),([1.2,2.,1.2],"outside")]:
        record = screen.evaluate(pos,mass,triangle)
        assert record["status"] == expected
        # Independently solve vertical force and both horizontal moment equations.
        w = -gravity_vector()[1]*mass
        reactions = np.linalg.solve(np.vstack((np.ones(3),np.array(triangle).T)), w*np.array([1,pos[0],pos[2]]))
        sign = np.min(reactions)/w
        assert expected == ("inside" if sign>1e-12 else "outside" if sign < -1e-12 else "boundary")
        for e in record["edges"]:
            (x,z),(xx,zz) = e["edge_xz_m"]
            axis = np.array([xx-x,0.,zz-z])
            moment = np.cross(np.asarray(pos)-[x,0.,z],mass*gravity_vector())
            assert e["signed_restoring_moment_nm"] == pytest.approx(moment @ axis/np.linalg.norm(axis))
    assert screen.evaluate(pos,mass,None)["status"] == "unassessed_missing_contacts"
    assert screen.evaluate([.4,2,.4],mass,triangle) == screen.evaluate([.4,2,.4],mass,[*reversed(triangle),[.1,.1],triangle[0]])


def test_reject_invalid_inputs():
    for points in ([],[[0,0],[1,0],[2,0]],[[0,0],[0,1],[1,np.nan]]):
        with pytest.raises(ValueError):
            screen.evaluate([0,0,0],1,points)
    with pytest.raises(ValueError):
        screen.evaluate([0,0,0],0,None)


def test_archive_and_centered_spans():
    report = screen.study()
    assert ARCHIVE.read_bytes() == (json.dumps(report,indent=2,allow_nan=False)+"\n").encode()
    for c in report["cases"]:
        reached = [r for r in c["rows"] if r["q_sha256"] is not None]
        missing = [r for r in c["rows"] if r["q_sha256"] is None]
        assert len(reached) == 3 and len(missing) == 1
        assert missing[0]["support"] is None and missing[0]["source_status"] == "outside_reach_bound"
        x,z = np.array(c["zero_margin_centered_spans_xz_m"])/2
        points = [[-x,-z],[x,-z],[x,z],[-x,z]]
        verdicts = [screen.evaluate(r["modeled_com_m"],c["modeled_mass_kg"],points)["status"] for r in reached]
        assert "outside" not in verdicts and "boundary" in verdicts
        assert all(r["support"]["status"] == "unassessed_missing_contacts" for r in reached)
