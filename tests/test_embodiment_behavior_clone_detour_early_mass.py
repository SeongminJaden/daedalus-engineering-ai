import json
from pathlib import Path

from projects.manipulator import embodiment_behavior_clone_detour_early_mass as model


def test_four_commands_only_and_continuous_handoff():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-early-mass-v1.json"
    doc=json.loads(path.read_text())
    fixed=model.fb.dynamics.load(*model.fit.SOURCE)["cases"]
    original=model.fit.access.loaded.model.source.matched.inputs()[-2]
    for name,cases in doc["cases"].items():
        plant=model.fit.access.tare.beam.section_arm(original,(50,70,int(name[0])))
        for key,row in cases.items():
            control=fixed[name][key]["motion"]
            m,h=row["motion"],row["hold"]
            q=m["motion"]["control_tick_q_rad"][:5]
            tau=m["applied_commands_nm"][:4]
            assert control["motion"]["control_tick_q_rad"][:5]==q
            assert control["applied_commands_nm"][:4]==tau
            assert m["applied_commands_nm"][4]!=control["applied_commands_nm"][4]
            assert row["fit"]["prefix_sha256"]==model.fb.bc._digest([q,tau])
            assert model.fit.estimate(plant,q,tau,1/48)["estimate_kg"]==row["fit"]["estimate_kg"]
            for k in ("q_rad","v_rad_s"):
                assert h["initial_state"][k]==m["arrival"][k]
            assert h["carried_integral_rad_s2"]==m["frozen_integral_rad_s2"]
            assert model.fit.known.hold.hold.combined.windows(h["poses"],h["commands"],.001)==h["first_end_ticks"]
            assert min(h["min_joint_travel_margin_rad"],m["control_tick_travel_margin_rad"])>0
            assert not h["clipped_updates"] and not m["motion"]["clipped_updates"]
