import json
from pathlib import Path

import numpy as np
from core.materials import get_material
from projects.manipulator import embodiment_behavior_clone_detour_two_structure as model


def test_full_roster_load_witnesses_and_clocks():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-two-structure-v1.json"
    doc=json.loads(path.read_text())
    archives={k:model.beam.fb.dynamics.load(*s) for k,s in model.SOURCES.items()}
    for name,cases in doc["cases"].items():
        arm=model.beam.replay.structural.beam.section_arm(model.beam.replay.structural.beam.split.model.source.matched.inputs()[-2],
                                                          (50,70,int(name[0])))
        link=arm.link("forearm")
        section=link.genome.section_properties()
        E=get_material(link.genome.material_id).axial_modulus_pa()
        for key,r in cases.items():
            assert r["plant_payload_kg"]==int(key)/1000 and r["plant_payload_kg"]!=r["controller_payload_kg"]
            assert r["sample_count"]==round(archives["destination"]["cases"][name][key]["completed_time_s"]*192)
            for stage,counts in r["stages"].items():
                source=archives[stage]["cases"][name][key]
                applied=(source["motion"]["applied_commands_nm"] if stage in ("outbound","inbound")
                         else [c["applied_nm"] for c in source["hold"]["commands"]])
                assert counts["verified_boundaries"]==1+len(applied)
                assert counts["torque_sha256"]==model.beam.fb.bc._digest(applied)
            for metric,w in r["peak_witnesses"].items():
                s=w["sample"]
                state=tuple(np.asarray(s[k]) for k in ("q_rad","v_rad_s","a_rad_s2"))
                mass=int(key)/1000
                load=model.beam.beam.inertia.wrench(arm,*state,mass,[0.,0.,0.])
                response=model.beam.beam.response(arm,(link.length_m,E*section.i_y_m4,E*section.i_x_m4),state,mass,load,"effective")
                assert response[metric]==s[metric]==r["metrics"][metric]
    for group in doc["screens"].values():
        both=group["both_payloads"]
        assert set(both["qualified"])==set(group["225"]["qualified"]) & set(group["275"]["qualified"])
