import math

import pytest

from projects.manipulator import embodiment_encoder_cross as cross


def test_cross_changes_only_one_encoder_channel_at_a_time():
    row = dict(start_s=1.,end_s=1.1,applied_nm=[.32],q_rad=[.124],qd_rad_s=[.0252])
    cases = {(p,v):cross.quantize([row],2*math.pi/2**p,v)[0] for p,v in cross.LEVELS}
    for p in (12,16):
        assert cases[p,.001]["q_rad"]==cases[p,.01]["q_rad"]
        assert cases[p,.001]["qd_rad_s"]!=cases[p,.01]["qd_rad_s"]
    for v in (.001,.01):
        assert cases[12,v]["qd_rad_s"]==cases[16,v]["qd_rad_s"]
        assert cases[12,v]["q_rad"]!=cases[16,v]["q_rad"]
    assert all(c["applied_nm"]==row["applied_nm"] for c in cases.values())
    with_target = dict(row,goal=[1.])
    assert cross.history_digest([row])==cross.history_digest([with_target])
    perturbed = dict(row,qd_rad_s=[.01])
    assert cross.history_digest([row])!=cross.history_digest([perturbed])


def test_paired_effects_preserve_conditioning_and_sign():
    rows = [dict(position_bits=p,velocity_step_rad_s=v,estimation=dict(mass_kg=mass),
                 at_3s=dict(position_norm_m=mass/100)) for (p,v),mass in zip(cross.LEVELS,(.52,.54,.51,.48))]
    eff = cross.effects(rows[::-1])
    assert [c["mass_change_kg"] for c in eff["coarsen_position"]]==pytest.approx([-.01,-.06])
    assert [c["terminal_position_norm_change_m"] for c in eff["coarsen_velocity"]]==pytest.approx([.0002,-.0003])


def test_archived_cell_matches_resolution_and_hold():
    prior = cross.source()
    coarse = next(e for e in prior["estimates"] if e["mode"]==prior["hold_mass_source"])
    row = cross.format_case(12,.01,coarse,prior["quantized_hold"],"archived")
    assert row["position_step_rad"]==coarse["position_step_rad"]
    assert row["velocity_step_rad_s"]==coarse["velocity_step_rad_s"]
    assert row["at_3s"]["time_s"]==3.
