import json
from pathlib import Path

from projects.manipulator import embodiment_behavior_clone_detour_two_rate as model


def test_independent_prefix_and_fixed_control_clock():
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-two-rate-v1.json"
    archive=json.loads(path.read_text())
    coarse=model.fb.dynamics.load(*model.SOURCE)["cases"]["3mm"]["275"]
    rows=archive["cases"]
    for k in ("fit","motion","hold"):
        assert rows["192"][k]==coarse[k]
    original=model.fit.access.loaded.model.source.matched.inputs()[-2]
    arm=model.fit.access.tare.beam.section_arm(original,(50,70,3))
    for row in rows.values():
        motion,hold=row["motion"],row["hold"]
        q=motion["motion"]["control_tick_q_rad"][:3]
        tau=motion["applied_commands_nm"][:2]
        assert len(motion["applied_commands_nm"])==25
        assert row["fit"]["prefix_sha256"]==model.fb.bc._digest([q,tau])
        assert row["fit"]["estimate_kg"]==model.fit.estimate(arm,q,tau,1/48)["estimate_kg"]
        assert model.fit.known.hold.hold.combined.windows(hold["poses"],hold["commands"],.001)==hold["first_end_ticks"]
        assert row["tick_60_speed_margin_m_s"]==.001-hold["poses"][60]["tcp_speed_m_s"]
    assert rows["192"]["fit"]["prefix_sha256"]!=rows["384"]["fit"]["prefix_sha256"]


def test_reject_rate_truncation():
    import pytest
    with pytest.raises(ValueError,match="Unsupported plant rate"):
        model.run(193)
