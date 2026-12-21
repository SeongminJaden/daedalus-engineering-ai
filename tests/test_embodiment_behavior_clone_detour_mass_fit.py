import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_mass_fit as model


def test_archive_and_blind_paired_fit(monkeypatch):
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-mass-fit-v1.json"
    archived=json.loads(path.read_text())
    assert model.study()==archived
    load=model.fb.dynamics.load
    def shuffled_labels(filename,digest):
        data=load(filename,digest)
        if filename==model.SOURCE[0]:
            for cases in data["cases"].values():
                cases["225"]["plant_payload_kg"],cases["275"]["plant_payload_kg"]=.275,.225
                for case in cases.values():
                    case.pop("hold")
        return data
    monkeypatch.setattr(model.fb.dynamics,"load",shuffled_labels)
    for a,b in zip(archived["cases"],model.study()["cases"],strict=True):
        assert a["estimate_kg"]==b["estimate_kg"] and a["label_kg"]!=b["label_kg"]
        assert a["interior_samples"]==24


def test_static_point_mass_identity_and_invalid_clock():
    original=model.access.loaded.model.source.matched.inputs()[-2]
    arm=model.access.tare.beam.section_arm(original,(50,70,3))
    q=model.known.hold.leg.protocol()[0]
    z=np.zeros_like(q)
    delta=model.access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
    torque=model.access.loaded.payload.torque(arm,q,z,z,None,delta=delta,payload_kg=.183)
    assert model.estimate(arm,[q]*3,[torque]*2,1/48)["estimate_kg"]==pytest.approx(.183,abs=1e-12)
    with pytest.raises(ValueError):
        model.estimate(arm,[q]*3,[torque]*2,0.)
