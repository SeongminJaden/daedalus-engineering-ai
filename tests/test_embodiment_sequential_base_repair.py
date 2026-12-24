import json
import numpy as np
import pytest
from projects.manipulator import embodiment_sequential_base_repair as study


def test_reproduce_all_pairs_and_missing_occurrences():
    result = study.study()
    archive = study.STOCK_PATH.with_name("embodiment-sequential-base-repair-v1.json")
    assert (json.dumps(result,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==archive.read_bytes()
    old = json.loads(study.STOCK_PATH.read_bytes())
    assert result["occurrences"] == old["occurrences"]
    assert set(result["poses"]) == set(old["states"])
    for key,row in result["poses"].items():
        assert len(row["pairs"]) == 15
        assert row["source_pairs_sha256"] == study.baseline.digest(old["states"][key]["pairs"])


def test_mass_inertia_and_overlap_transitions():
    archive = study.STOCK_PATH.with_name("embodiment-sequential-base-repair-v1.json")
    result = json.loads(archive.read_bytes())
    for d in result["designs"]:
        original, repaired = d["variants"]
        assert repaired["mass_kg"]-original["mass_kg"] == pytest.approx(.243)
        delta = np.array(repaired["local_com_inertia_kg_m2"])-original["local_com_inertia_kg_m2"]
        np.testing.assert_allclose(delta,np.diag([.00245025,.00089505,.00246645]))
    old = json.loads(study.STOCK_PATH.read_bytes())
    transitions = []
    for key,new in result["poses"].items():
        for a,b in zip(old["states"][key]["pairs"],new["pairs"],strict=True):
            if not a["adjacent"] and a["status"] != b["status"]:
                assert a["pair"] == b["pair"] == ["base_column","forearm"]
                transitions.append(b["status"])
    assert sorted(transitions) == sorted(["positive_gap","positive_material_overlap"]*2)
