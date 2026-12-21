import json
from pathlib import Path

import numpy as np

from projects.manipulator import embodiment_behavior_clone_detour_hub as model


def test_hub_partition_and_boundary_contact():
    stock = (np.zeros(3), np.eye(3), np.array([.05,.05,.035]))
    regions = dict(model.pieces(stock,"elbow",40))
    cap = (np.array([-.05,-.005,0.]),np.eye(3),np.array([.01,.005,.01]))
    assert model.classify(regions["inside"],cap)[0] == "envelope_overlap"
    assert model.classify(regions["outside"],cap)[0] == "contact_or_unresolved"
    small = (cap[0],cap[1],cap[2]*.5)
    assert model.classify(regions["outside"],small)[0] == "separated"


def test_replay_and_rejected_parents():
    doc = model.study()
    file = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-hub-v1.json"
    assert doc == json.loads(file.read_text())
    rows = [r for r in doc["rows"] if r["results"]]
    assert len(rows) == 3 and len(doc["rows"]) == 9
    for row in rows:
        for phase in row["results"].values():
            for regions in phase.values():
                for part in regions.values():
                    assert sum(part["counts"].values()) == 711
            assert phase["elbow"]["outside"]["counts"] == {"separated": 711}
            assert phase["wrist"]["outside"]["counts"] == {"envelope_overlap": 711}
            for end in ("elbow", "wrist"):
                assert phase[end]["inside"]["counts"] == {"envelope_overlap": 711}
