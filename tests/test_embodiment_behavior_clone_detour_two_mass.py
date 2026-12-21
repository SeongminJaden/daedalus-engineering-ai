import json
from pathlib import Path

import pytest
from projects.manipulator import embodiment_behavior_clone_detour_two_mass as model


def test_shortest_prefix_and_pairing():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-two-mass-v1.json"
    study=json.loads(path.read_text())
    four=model.early.fb.dynamics.load(*model.SOURCE)["cases"]
    for name,rows in study["cases"].items():
        for key,r in rows.items():
            old=four[name][key]
            m=r["motion"]
            controls=old["motion"]["applied_commands_nm"]
            assert m["applied_commands_nm"][:2]==controls[:2] and m["applied_commands_nm"][2]!=controls[2]
            q=old["motion"]["motion"]["control_tick_q_rad"][:3]
            assert q==m["motion"]["control_tick_q_rad"][:3]
            assert r["fit"]["prefix_sha256"]==model.early.fb.bc._digest([q,controls[:2]])
            assert r["fit"]["interior_samples"]==1 and old["fit"]["interior_samples"]==3
            h=r["hold"]
            assert h["first_end_ticks"]==model.early.fit.known.hold.hold.combined.windows(h["poses"],h["commands"],.001)
            assert study["comparison"][name][key]==dict(two=model.metrics(r),four=model.metrics(old))
            assert h["release_eligible"]==(h["first_end_ticks"]["combined"] is not None)


def test_too_short_for_centered_difference():
    with pytest.raises(ValueError):
        model.early.run(2,1)
