from projects.manipulator.embodiment_cartesian import cartesian_rows


def test_pairing_split_and_control():
    rows = list(cartesian_rows())
    assert len(rows)==len({r["row_id"] for r in rows})==15
    assert len({r["initial_q_rad"] for r in rows})==1
    for task in {r["task_id"] for r in rows}:
        group = [r for r in rows if r["task_id"]==task]
        assert len({r["target_world_m"] for r in group})==len({r["split"] for r in group})==1
        assert len({r["design_sha256"] for r in group})==3
    held = list(cartesian_rows("held_out"))
    assert held == [r for r in rows if r["split"]=="held_out"]
    assert [sum(r["success"] for r in held if r["forearm_change_m"]==d) for d in (-.02,0,.02)]==[1,2,2]
    assert all(r["position_status"]=="outside_reach_bound" for r in rows if r["split"]=="negative_control")


def test_low_rating_keeps_reached_position():
    for row in cartesian_rows("development",(.01,)*6):
        assert row["position_status"]=="reached" and not row["torque_passes"] and not row["success"]


def test_far_target_tolerance_overlaps_only_reference_reach_boundary():
    short, reference, long_arm = [r for r in cartesian_rows("held_out") if r["task"]=="far_forward"]
    assert short["position_status"]=="outside_reach_bound"
    assert short["outer_reach_excess_m"] > short["position_tolerance_m"]
    assert 0 < reference["outer_reach_excess_m"] <= reference["retarget_error_m"] <= .005
    assert long_arm["outer_reach_excess_m"] < 0 and long_arm["success"]
