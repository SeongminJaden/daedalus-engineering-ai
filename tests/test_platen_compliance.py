"""Closed-form checks for the vertical roller spring calculation."""
import numpy as np
import pytest

from scripts.measure_platen_compliance import reactions


def test_middle_crown_engages_neighbors_only_after_gap_closes():
    lanes = [np.array([[x, y]]) for x, y in [(-50., 0.), (0., .4), (50., 0.)]]
    assert reactions(lanes, .2)["shares"] == pytest.approx([0., 1., 0.])
    # Full travel of 1 mm gives a common outer compression of (1 - .4)/3.
    assert reactions(lanes, 1.)["shares"] == pytest.approx([.2, .6, .2])
    with pytest.raises(ValueError, match="travel"):
        reactions(lanes, 0.)


def test_offset_load_and_unreachable_equilibrium():
    lanes = [np.array([[x, 0.]]) for x in (-30., 50.)]
    result = reactions(lanes, 1.)
    assert result["shares"] == pytest.approx([.625, .375])
    assert np.tan(np.radians(result["pitch_deg"])) == pytest.approx(.25/80)
    with pytest.raises(ValueError, match="moment"):
        reactions(lanes[1:], 1.)


def test_third_contact_searches_every_vertex_of_free_roller():
    from scripts.measure_platen_compliance import third_contact
    lanes = [np.array([[-51., -.8], [-49., -.75]]), np.array([[1., 0.]]), np.array([[51., 0.]])]
    # The load line must lie between supporting crowns.
    with pytest.raises(ValueError, match="bracketing"):
        third_contact(lanes, 0.)
    lanes[1][0, 0] = -1.
    lanes[0][0, 1] = -.76
    transition = third_contact(lanes, 0.)
    # Leftmost vertex closes first despite starting farther below the plane.
    assert transition["entering_index"] == 0
    travel = transition["full_load_travel_mm"]
    assert travel == pytest.approx(.76 / (51/52 + 50*50/52**2))
    assert reactions(lanes, travel*.99)["shares"][0] == 0
    assert reactions(lanes, travel*1.01)["shares"][0] > 0


def test_public_crowns_reproduce_archived_loads_by_force_and_moment_balance():
    import json
    from itertools import product
    from pathlib import Path

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    record = json.loads((data / "workcell-web-400-platen-compliance.json").read_text())
    for key in ("source", "decoded"):
        lanes = [np.asarray(points) for points in record[key]["crown_xy_mm"]]
        for case in record[key]["cases"]:
            travel = case["full_load_travel_mm"]
            assert reactions(lanes, travel)["shares"] == pytest.approx(case["shares"], abs=1e-8)
            # Independently enumerate one contact vertex per loaded roller.
            # Solve for height and slope using sum(F)=1 and sum(x*F)=0.
            for choice in product(*[[None, *lane] for lane in lanes]):
                active = [p for p in choice if p is not None]
                if len(active) < 2:
                    continue
                x, y = np.array(active).T
                basis = np.column_stack((np.ones(len(x)), x))
                h, slope = np.linalg.solve(basis.T @ basis, basis.T @ y - [travel, 0.])
                if abs(slope) > np.tan(np.radians(2.)):
                    continue
                shares = np.zeros(3)
                shares[[p is not None for p in choice]] = (y - h - slope*x)/travel
                if min(shares) < -1e-9:
                    continue
                if all(max(lane[:, 1] - slope*lane[:, 0]) <= h + travel*f + 1e-10
                       for lane, f in zip(lanes, shares)):
                    assert shares == pytest.approx(case["shares"], abs=1e-8)
                    assert np.degrees(np.arctan(slope)) == pytest.approx(case["pitch_deg"], abs=1e-8)
                    break
            else:
                pytest.fail("No equilibrium among archived crown vertices")


def test_phase_sweep_carries_a_high_point_between_quadrants():
    from scripts.measure_platen_phase import sweep, summarize

    # Only the middle point moves. At +90 degrees it rises 0.6 mm
    # above both neighbors, so it alone carries the 0.5 mm case.
    profiles = [np.array([[r, 0.]]) for r in (0., .6, 0.)]
    centers = np.array([[-50., 0.], [0., 0.], [50., 0.]])
    shares = sweep(profiles, centers, .5, 4)
    assert shares[1] == pytest.approx([0., 1., 0.])
    assert shares[3] == pytest.approx([.5, 0., .5])
    assert np.allclose(shares.sum(axis=1), 1.)
    result = summarize(shares)
    assert result["middle_peak_deg"] == 90.
    assert result["middle_above_half"] == 1
    assert result["all_above_two_percent"] == 2


def test_profile_control_uses_roller_ids_and_preserves_the_other_two():
    from scripts.measure_platen_phase import mixed_profiles

    ids = [19, 20, 21]
    source = ["a", "b", "c"]
    web = ["A", "B", "C"]
    assert mixed_profiles(ids, source, web, (20,)) == ["a", "B", "c"]
    assert mixed_profiles(ids, source, web, (19, 21)) == ["A", "b", "C"]
    with pytest.raises(ValueError):
        mixed_profiles(ids, source, web[:2], (19,))


def test_support_shift_recovers_translation_but_leaves_radial_change():
    from scripts.measure_platen_phase import fit_support_shift

    square = np.array([[-1., -1.], [-1., 1.], [1., 1.], [1., -1.]])
    translation = [.023, -.074]
    shifted = fit_support_shift(square, square + translation)
    assert shifted["shift_xy_mm"] == pytest.approx(translation)
    assert shifted["rms_after_mm"] < 1e-12
    larger = fit_support_shift(square, square * 1.2 + translation)
    assert larger["shift_xy_mm"] == pytest.approx(translation)
    assert larger["rms_after_mm"] >= .2


def test_shift_and_scale_fit_separates_uniform_growth_from_shape_change():
    from scripts.measure_platen_phase import fit_support_shift

    rectangle = np.array([[-2., -1.], [-2., 1.], [2., 1.], [2., -1.]])
    offset = [.03, -.07]
    fit = fit_support_shift(rectangle, rectangle*1.04 + offset, fit_scale=True)
    assert fit["scale"] == pytest.approx(1.04)
    assert fit["shift_xy_mm"] == pytest.approx(offset)
    assert fit["rms_after_mm"] < 1e-12
    stretched = fit_support_shift(rectangle, rectangle*[1., 1.1], fit_scale=True)
    assert stretched["rms_after_mm"] > .01
    with pytest.raises(ValueError, match="identifiable"):
        fit_support_shift(np.zeros((1, 2)), rectangle, fit_scale=True)


def test_phase_fit_recovers_rotated_asymmetric_profile_and_scale():
    from scripts.measure_platen_phase import fit_support_phase

    profile = np.array([[-2., -1.], [1., -1.], [2., .5], [-.6, 1.5]])
    angle = np.radians(37.5)
    c, s = np.cos(angle), np.sin(angle)
    rotated = profile @ np.array([[c, s], [-s, c]])
    fit = fit_support_phase(profile, 1.03*rotated + [.07, -.03])
    assert fit["rotation_deg"] == 37.5
    assert fit["shift_xy_mm"] == pytest.approx([.07, -.03])
    assert fit["scale"] == pytest.approx(1.03)
    assert fit["rms_after_mm"] < 1e-12


def test_triplet_sweep_rebases_load_line_and_includes_both_edges():
    from scripts.measure_platen_phase import triplet_sweep

    axes = np.array([[1. + .05*i, .78] for i in range(5)])
    profiles = [np.array([[0., 0.]]) for _ in axes]
    profiles[2] = np.array([[.6, 0.]])
    rows = triplet_sweep(profiles, axes, .5, 4)
    assert [r["center"] for r in rows] == [1, 2, 3]
    assert rows[1]["full"]["middle_above_half"] == 1
    assert rows[1]["majority_steps"] == [1]
    assert rows[1]["alternate"]["middle_above_half"] == 0
    assert all(r["full"]["samples"] == 4 for r in rows)
    with pytest.raises(ValueError):
        triplet_sweep(profiles[:-1], axes, .5, 4)


def test_phase_selection_wraparound_and_missing_placement():
    from scripts.select_platen_phases import select

    def row(center, hits):
        return dict(center=center, full={"samples": 8}, majority_steps=hits)
    rows = [row(1, [7, 0, 1]), row(2, [7, 0, 1, 5])]
    assert select(rows, neighbors=True) == [dict(degrees=0., centers=[1, 2])]
    with pytest.raises(ValueError, match="placement 3"):
        select(rows + [row(3, [2])], neighbors=True)


def test_three_angles_cover_the_export_and_no_pair_does():
    import json
    from itertools import combinations
    from pathlib import Path
    from scripts.select_platen_phases import select

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    record = json.loads((data / "workcell-web-400-platen-phase.json").read_text())
    rows = record["all_triplets"]["decoded"]
    sets = [{r["center"] for r in rows if j in r["majority_steps"]} for j in range(144)]
    assert max(len(a | b) for a,b in combinations(sets, 2)) < len(rows)
    for neighbors, size in ((False, 3), (True, 6)):
        chosen = select(rows, neighbors=neighbors)
        assert len(chosen) == size
        assert set().union(*(set(x["centers"]) for x in chosen)) == set(range(1, 23))
        for item in chosen:
            j = round(item["degrees"]/2.5)
            for delta in ((-1, 0, 1) if neighbors else (0,)):
                assert set(item["centers"]) <= sets[(j+delta) % 144]


def test_short_replay_checks_nominal_and_shifted_spring_travel():
    from scripts.replay_platen_phases import replay

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    profiles = [np.array([[r, 0.]]) for r in (0., .13, 0.)]
    nominal = replay(profiles, axes, [90., 270.], .5)
    assert nominal["centers_by_angle"] == [[1], []]
    assert not nominal["missed_centers"]
    assert replay(profiles, axes, [90., 270.], .6)["missed_centers"] == [1]


def test_common_plan_requires_the_same_angle_across_spring_settings():
    from scripts.replay_platen_phases import common_plan

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    profiles = [np.array([[r, 0.]]) for r in (0., .13, 0.)]
    rows = [dict(center=1, full={"samples": 4}, majority_steps=[1])]
    assert common_plan(profiles, axes, (.4,), rows) == [dict(degrees=90., centers=[1])]
    with pytest.raises(ValueError, match="placement 1"):
        common_plan(profiles, axes, (.4, .6), rows)


def test_half_degree_offset_moves_a_marginal_replay_below_half_load():
    from scripts.replay_platen_phases import phase_offset_check

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    profiles = [np.array([[r, 0.]]) for r in (0., .25, 0.)]
    cases = phase_offset_check(profiles, axes, [30.], [.5], [-.5, .5])
    assert cases[0]["missed_centers"] == [1]
    assert cases[1]["missed_centers"] == []


def test_shared_phase_error_rejects_a_marginal_grid_hit():
    from scripts.replay_platen_phases import common_plan

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    profiles = [np.array([[r, 0.]]) for r in (0., .2501, 0.)]
    rows = [dict(center=1, full={"samples": 12}, majority_steps=[1, 3])]
    assert common_plan(profiles, axes, (.5,), rows)[0]["degrees"] == 30.
    selected = common_plan(profiles, axes, (.5,), rows, (0., -.5, .5))
    assert selected == [dict(degrees=90., centers=[1])]


def test_independent_rotation_errors_change_center_majority():
    from scripts.replay_platen_phases import independent_offsets

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    profiles = [np.array([[r, 0.]]) for r in (0., .25, 0.)]
    study = independent_offsets(profiles, axes, [30.], .5, (-.5, .5))
    row = study["placements"][0]
    assert study["cases_per_center"] == 8
    assert row["majority_cases"] == 4
    assert row["offsets_at_weakest_deg"][1] == -.5


def test_support_hull_preserves_directional_maxima_and_rejects_swapped_asset():
    from scripts.replay_roller_hulls import hull_profiles, verify

    points = np.array([[0., 0.], [1., 0.], [0., 1.], [.2, .2], [1., 0.]])
    hull = np.array(hull_profiles([points])[0])
    assert len(hull) == 3
    theta = np.linspace(0., 2*np.pi, 73)
    normals = np.array([np.cos(theta), np.sin(theta)])
    assert (hull @ normals).max(axis=0) == pytest.approx((points @ normals).max(axis=0))
    record = {"offset_plan": {"plan": []}, "source": {"sha256": "a", "independent_phase_check": {}}}
    with pytest.raises(ValueError, match="Wrong profile set"):
        verify({"source": {"sha256": "b", "xy_mm": [hull]}}, np.zeros((1, 2)), record)


def test_phase_mask_detects_a_swapped_hit_with_identical_summary():
    from scripts.replay_platen_phases import independent_offsets
    from scripts.replay_roller_hulls import check_placement

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    profiles = [np.array([[r, 0.]]) for r in (0., .6, 0.)]
    def replay(angles):
        return independent_offsets(profiles, axes, angles, .5, (0.,))["placements"][0]
    first, second = replay([90., 270.]), replay([270., 90.])
    assert first["majority_bits_hex"] == "80" and second["majority_bits_hex"] == "40"
    assert first["majority_cases"] == second["majority_cases"] == 1
    assert first["weakest_peak_share"] == second["weakest_peak_share"]
    with pytest.raises(ValueError, match="Replay mismatch"):
        check_placement(first, second, "control")


def test_precision_comparison_distinguishes_angle_changes_from_case_losses():
    from scripts.measure_roller_precision import compare, decisions

    def record(mask):
        return dict(cases_per_center=2, placements=[dict(majority_bits_hex=mask)])
    # First case swaps its hit, second case loses its only hit.
    assert compare(record("a0"), record("40"), 2) == dict(lost=2, gained=1, changed_cases=1)
    with pytest.raises(ValueError, match="padding"):
        decisions(record("a1")["placements"], 2, 2)


def test_rounding_witness_keeps_alternate_angle_and_rejects_wrong_mask():
    from scripts.measure_roller_precision import witnesses
    from scripts.replay_platen_phases import independent_offsets

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    angles = [90., 45.]
    original = [np.array([[r, 0.]]) for r in (0., .4, 0.)]
    rounded = [p * .375 for p in original]
    ref, trial = [independent_offsets(p, axes, angles, .5, (0.,)) for p in (original, rounded)]
    args = ref, trial, original, rounded, axes, angles
    row, = witnesses(*args, case_only=False)
    assert row["center"] == 1 and row["offsets_deg"] == (0., 0., 0.)
    assert row["rounded"][0] > .5 > row["rounded"][1]
    assert witnesses(*args, case_only=True) == []
    trial["placements"][0]["majority_bits_hex"] = "00"
    with pytest.raises(ValueError, match="phase mask"):
        witnesses(*args, case_only=True)


def test_fallback_uses_local_phase_and_rejects_uncovered_grid():
    from scripts.check_roller_fallback import choose

    axes = np.array([[.75, .78], [.8, .78], [.85, .78]])
    profiles = [np.array([[r, 0.]]) for r in (0., .4, 0.)]
    best = choose(profiles, axes, (0., 90., 0.), .5, 4)
    assert best["degrees"] == 0. and best["qualifying"] == 1
    assert best["peak"] == pytest.approx(13/15)
    with pytest.raises(ValueError, match="No majority"):
        choose(profiles, axes, (0., 0., 0.), .5, 2)


def test_unequal_roller_stiffness_balances_force_and_releases_low_contacts():
    lanes = [np.array([[x, 0.]]) for x in (-50., 0., 50.)]
    # A level platen compresses these three springs equally.
    result = reactions(lanes, .6, stiffness_ratios=[1., 2., 1.])
    assert result["shares"] == pytest.approx([.25, .5, .25])
    assert result["pitch_deg"] == pytest.approx(0.)
    lanes[1][0, 1] = .5
    assert reactions(lanes, .6, stiffness_ratios=[1., 2., 1.])["shares"] == pytest.approx([0., 1., 0.])
    assert reactions(lanes, .6, stiffness_ratios=[.5]*3)["shares"] == pytest.approx(
        reactions(lanes, 1.2)["shares"])
    for ratios in ([1., 1.], [1., 0., 1.], [1., np.nan, 1.]):
        with pytest.raises(ValueError, match="stiffness"):
            reactions(lanes, .6, stiffness_ratios=ratios)


def test_rescan_tracks_missed_cases_separately_from_common_angle_hits():
    from scripts.rescan_roller_stiffness import coverage

    shares = np.array([[.5, .4, .9], [.51, .43, .2], [.49, .6, .1]])
    result = coverage(shares, 0)
    assert result["best_step"] == 2
    assert result["recovered"] == 1 and result["recovered_anywhere"] == 2
    assert result["lowest_individual_peak"] == pytest.approx(.51)
    with pytest.raises(ValueError, match="No missed"):
        coverage(np.ones((2, 3)), 0)


def test_center_16_refined_angles_add_five_distinct_majorities():
    import json
    from pathlib import Path
    from scripts.check_roller_stiffness import samples

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    axes = np.array(read("roller-width")["axes_xy_m"])[15:18]
    hulls = read("roller-hulls")
    for key, counts in (("source", [0, 0, 0]), ("decoded", [3, 6, 8])):
        profiles = list(map(np.asarray, hulls[key]["xy_mm"][15:18]))
        seen = set()
        for angle, expected in zip((157.5, 157., 158.), counts, strict=True):
            rows = samples(profiles, axes, angle, [0., -.5, .5], 1.1, [(1.1, .9, 1.1)])
            seen.update(r["offsets_deg"] for r in rows if r["share"] > .5)
            assert len(seen) == expected


def test_bias_plan_allows_different_commands_to_cover_the_same_case():
    from scripts.check_roller_angle_bias import plan

    # One sharp hit in the middle. Each of three biases needs a different command.
    hits = np.array([[False], [False], [True], [False], [False]])
    assert plan(hits, range(100, 105), [-1, 0, 1]) == [101, 102, 103]
    assert plan(hits, range(100, 105), [0]) == [102]
    with pytest.raises(ValueError, match="No observed"):
        plan(~np.ones_like(hits), range(100, 105), [0])


def test_varying_command_error_preserves_within_command_correlation():
    from scripts.check_roller_command_error import distribution

    # Either fixed error covers both triplets. Switching errors can lose both.
    hits = np.array([[[1, 1], [0, 0]], [[0, 0], [1, 1]]], dtype=bool)
    assert distribution(hits) == dict(sequences=4, counts=[1, 0, 3],
                                      guaranteed_triplets=0, fixed_error_counts=[2, 2])
    # A repeated outcome still represents two distinct sequences of errors.
    hits[0] = True
    assert distribution(hits)["counts"] == [0, 0, 4]
    assert distribution(hits)["guaranteed_triplets"] == 2
    with pytest.raises(ValueError, match="nonempty"):
        distribution(hits[:0])


def test_share_gap_preserves_phase_and_allows_error_to_change_at_each_command():
    from itertools import product
    from scripts.check_roller_share_gap import separation

    source = np.array([[[.2, .3], [.1, .2]], [[.3, .4], [.2, .2]]])
    decoded = np.array([[[.4, .1], [.6, .2]], [[.5, .7], [.2, .5]]])
    result = separation(source, decoded)
    peaks = [max(decoded[0, i, k], decoded[1, j, k]) for i, j, k in product(range(2), repeat=3)]
    assert result["worst_peak_gap"] == pytest.approx(min(peaks)-source.max())
    assert result["decoded_minimum"] == pytest.approx([.1, .2])
    with pytest.raises(ValueError, match="matching"):
        separation(source, decoded[:1])
    decoded[0, 0, 0] = np.nan
    with pytest.raises(ValueError, match="Nonfinite"):
        separation(source, decoded)


def test_transfer_distinguishes_paired_growth_from_disjoint_ranges():
    from scripts.check_roller_transfer import transfer

    source = np.array([.2, .3])
    paired = transfer(source, source+.05, .32)
    assert paired["paired_delta_range"] == pytest.approx([.05, .05])
    assert not paired["increasing"] and not paired["threshold_separates"]
    assert transfer(source, source+.2, .35)["threshold_separates"]
    assert not transfer(source, source+.2, .3)["threshold_separates"]
    assert transfer(source, source-.15, .1)["decreasing"]
    with pytest.raises(ValueError, match="finite paired"):
        transfer(source, source[:1], .32)


def test_shared_roller_assignment_tracks_opposite_changes_in_neighboring_windows():
    from scripts.isolate_roller_reversal import compare, subsets

    local = {window: {chosen: np.array([.4 + sign*.1*(2 in chosen)]) for chosen in subsets(window)}
             for window, sign in [((1, 2, 3), 1), ((2, 3, 4), -1)]}
    rows = compare(local, (1, 2, 3, 4))
    assert len(rows) == 16
    for row in rows:
        present = 2 in row["web_ids"]
        assert row["matching_signs"] == (2 if present else 0)
        assert row["worst_source_difference"] == pytest.approx(.1 if present else 0.)
        assert row["worst_share_error"] == pytest.approx(0. if present else .1)


def test_restoration_replays_the_selected_pair_even_when_the_best_choice_changes():
    from scripts.validate_roller_restoration import assess
    from scripts.isolate_roller_reversal import subsets

    ids = (1, 2, 3)
    def table(weights):
        return {ids: {group: np.array([.2+sum(weights[i-1] for i in group)]) for group in subsets(ids)}}
    grid = assess(table([.1, .2, .3]), ids, [0.], (1, 2))
    mid = assess(table([.3, .2, .1]), ids, [1.25], (1, 2), grid["minimum_worst_by_budget"])
    assert mid["minimum_worst_by_budget"][2]["restored"] == (1, 2)
    replay = mid["grid_choices_replayed"][2]
    assert replay["restored"] == (2, 3)
    assert replay["worst_difference"] == pytest.approx(.3)
    assert mid["corrected"]["difference"] == pytest.approx(.1)


def test_restore_boundary_uses_only_profiles_inside_the_neighbor_window():
    from scripts.validate_roller_restoration import center_effect

    table = {(): np.array([.3, .3]), (18, 19, 20): np.array([.4, .2]),
             (19, 20): np.array([.32, .1])}
    result = center_effect((18, 19, 20), table, (16, 17, 18))
    assert result["center"] == 19 and result["improved"] == result["worsened"] == 1
    assert result["corrected_max"] == pytest.approx(.2)


def test_restoration_planner_matches_exhaustive_overlapping_triplets():
    from itertools import combinations
    from scripts.plan_roller_restoration import optimize, replay

    costs = np.random.default_rng(17).integers(0, 20, size=(6, 8)).tolist()
    for count, (peak, chosen) in enumerate(optimize(costs)):
        def direct(group):
            return max(row[int("".join(str(int(j in group)) for j in range(i, i+3)), 2)]
                       for i, row in enumerate(costs))
        assert len(chosen) == count
        assert peak == direct(chosen) == min(map(direct, combinations(range(8), count)))
        assert replay(costs, chosen)["peak"] == peak
    with pytest.raises(ValueError, match="eight"):
        optimize([[0.]*7])


def test_profile_limit_counts_ties_and_required_originals():
    from scripts.roller_error_limits import feasible

    # Either of the first two rollers must be original, and the third must be original.
    costs = [[1., 1., 1., .2, 1., .2, 1., .2], [.2]*8]
    assert feasible(costs, .2) == dict(minimum=2, choices=2, required_at_minimum=[2])
    assert feasible(costs, .19) is None
    assert feasible(costs, 1.) == dict(minimum=0, choices=1, required_at_minimum=[])
    with pytest.raises(ValueError, match="finite"):
        feasible(costs, float("nan"))


def test_failed_roller_window_excludes_the_local_pattern_only():
    from scripts.refine_roller_limits import refine, window_code

    assert window_code(3, (1, 2, 4, 5)) == 5
    costs = [[0.]*8 for _ in range(3)]
    def evaluate(chosen):
        return dict(center=2, peak=.1 if 2 in chosen else .3)
    plan = refine(costs, .2, evaluate)
    assert plan["selected"] == (2,) and plan["minimum"] == 1
    assert plan["selection_peak"] == .1 and plan["attempts"][0]["selected"] == ()
    assert costs == [[0.]*8 for _ in range(3)]


def test_restoration_phase_includes_all_distinct_angles_and_matching_controls():
    import json
    from pathlib import Path
    from scripts.check_restoration_phase import witnesses

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    plans = json.loads((data / "workcell-web-400-refined-limits.json").read_text())["plans"]
    angles = witnesses(plans)
    assert angles == [6.875, 51.875, 53.125, 173.125, 186.875, 233.125]
    archive = json.loads((data / "workcell-web-400-restoration-phase.json").read_text())
    assert archive["angles_deg"] == angles
    for case in archive["cases"]:
        failures = case["failures"]
        assert len(failures) == case["exceeded"]
        assert all(r["difference"] > case["limit"] for r in failures)
        aligned = [r for r in failures if not any(r["offsets_deg"])]
        assert len(aligned) == case["aligned_exceeded"]
        if case["variant"] == "prior":
            original, = [p for p in plans if p["limit"] == case["limit"]]
            assert aligned[0]["difference"] == pytest.approx(original["attempts"][0]["peak"])
        else:
            assert not aligned


def test_phase_holdout_brackets_every_peak_without_reusing_the_selection_grid():
    import json
    from pathlib import Path
    from scripts.check_restoration_phase import holdout_angles

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    prior = json.loads((data / "workcell-web-400-restoration-phase.json").read_text())
    angles = holdout_angles(prior["angles_deg"])
    assert len(angles) == len(set(angles)) == 36
    assert all(0 <= a < 360 and a % .625 == .3125 for a in angles)
    for peak in prior["angles_deg"]:
        assert peak-.3125 in angles and peak+.3125 in angles
    archive = json.loads((data / "workcell-web-400-phase-holdout.json").read_text())
    assert archive["angles_deg"] == angles
    assert archive["comparisons_per_case"] == 22*36*27
    expected = {(r["limit"], r["variant"]): r["selected"] for r in prior["cases"] if r["variant"] != "prior"}
    assert {(r["limit"], r["variant"]): r["selected"] for r in archive["cases"]} == expected
    for row in archive["cases"]:
        assert row["exceeded"] == len(row["failures"])
        assert row["aligned_exceeded"] == sum(not any(r["offsets_deg"]) for r in row["failures"])


def test_restoration_rate_comparison_requires_paired_controls_and_strict_exceedance():
    from scripts.validate_restoration_rates import compare

    def row(share, offsets=(0., 0., 0.), rates=(1., 1., 1.)):
        return dict(share=share, offsets_deg=offsets, stiffness_ratios=rates)
    ref = [row(.25), row(.625)]
    result = compare(ref, [row(.5), row(.25)], .25)
    assert result["exceeded"] == 1 and result["worst"]["difference"] == .375
    for mismatch in (row(.25, offsets=(0., .5, 0.)), row(.25, rates=(.9, 1., .9))):
        with pytest.raises(ValueError, match="Mismatched"):
            compare(ref, [ref[0], mismatch], .25)


def test_local_rate_substitution_counts_neighbor_failures_separately():
    from scripts.isolate_restoration_rates import summarize

    def trial(i, failures, peak):
        return [dict(center=i, exceeded=failures, difference=peak)]
    tables = {5: {(): trial(5, 3, .4), (6,): trial(5, 1, .3)},
              6: {(): trial(6, 7, .8), (6, 7): trial(6, 0, 0.)}}
    row = summarize(tables, (6, 7), 6)
    assert row["target_exceeded"] == 0 and row["target_peak"] == 0.
    assert row["total_exceeded"] == 1 and row["worst"]["center"] == 5


def test_conveyor_peak_need_not_have_the_most_exceedances():
    from scripts.replay_restoration_rates import summarize

    rows = [dict(center=i, revised=dict(exceeded=n, pairs=10, worst=dict(difference=d)))
            for i, n, d in [(1, 7, .3), (2, 0, .1), (3, 1, .4)]]
    assert summarize(rows, "revised") == dict(failing_centers=[1, 3], exceeded=8,
        pairs=30, worst=dict(center=3, difference=.4))


def test_shifted_plan_keeps_every_triplet_touching_a_decoded_roller(monkeypatch):
    from scripts import replay_restoration_rates as replay

    case = dict(center=6, degrees=7.1875, fixed=[1, 2, 3, 4, 5, 7, 8, 9, 10], limit=.21)
    seen = []

    def trial(i, profiles, axes, study, frozen):
        assert set(frozen["fixed"]) == set(range(1, 12))
        seen.append((frozen["degrees"], i))
        return dict(center=i, revised=dict(exceeded=int(i == 11), pairs=729,
                                           worst=dict(difference=.25 if i == 11 else .1)))

    monkeypatch.setattr(replay, "placement", trial)
    result = replay.shifted_plan({}, range(13), {}, case)
    assert result["active_centers"] == [1, 11]
    assert seen == [(d, i) for d in (5.9375, 8.4375, 97.1875, 187.1875) for i in (1, 11)]
    assert all(r["pairs"] == 1458 and r["exceeded_by_center"] == [0, 1] for r in result["results"])
    assert 6 not in case["fixed"] and 11 not in case["fixed"]


def test_half_turn_changes_load_when_only_roller_ten_uses_web_geometry():
    import json
    from pathlib import Path

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    hulls = json.loads((data / "workcell-web-400-roller-hulls.json").read_text())
    axes = np.array(json.loads((data / "workcell-web-400-roller-width.json").read_text())["axes_xy_m"])

    def middle(degrees, variant):
        lanes = []
        for i, offset in zip((9, 10, 11), (.5, .5, -.5)):
            points = np.array(hulls[variant if i == 10 else "source"]["xy_mm"][i])
            z = (points[:, 0] + 1j * points[:, 1]) * np.exp(1j * np.deg2rad(degrees + offset))
            lanes.append(np.column_stack([z.real, z.imag]) + 1000 * (axes[i] - axes[10]))
        return reactions(lanes, .8, stiffness_ratios=[1.1]*3)["shares"][1]

    assert middle(7.1875, "source") == pytest.approx(.320184776)
    assert middle(7.1875, "decoded") == pytest.approx(.324179057)
    assert middle(187.1875, "source") == pytest.approx(.320188112)
    assert middle(187.1875, "decoded") == pytest.approx(.644967324)


def test_half_turn_controls_separate_known_shift_and_scale():
    from scripts.isolate_half_turn import controls

    source = np.array([[-2., -1.], [2., -1.], [0., 3.]])
    shift = np.array([.1, -.2])
    fit, variants = controls(source, 1.03*source + shift)
    assert fit["scale"] == pytest.approx(1.03)
    assert variants["shift_only"] == pytest.approx(source + shift)
    assert variants["scale_only"] == pytest.approx(1.03*source)
    assert variants["fitted"] == pytest.approx(variants["web"])
    assert variants["recentered"] == pytest.approx(1.03*source)
    assert variants["residual"] == pytest.approx(source)


def test_half_turn_counts_paired_failures_not_only_totals(monkeypatch):
    from scripts import isolate_half_turn as turn

    def mock_samples(lanes, axes, degrees, offsets, travel, rates):
        return [dict(share=x, offsets_deg=[i]*3, stiffness_ratios=[1.]*3)
                for i, x in enumerate(lanes[1])]

    monkeypatch.setattr(turn, "samples", mock_samples)
    study = dict(trials=[dict(center=6, travel_mm=.8)], offsets_deg=[], rates=[])
    result = turn.replay([None, [0., 0.], None], dict(web=[.5, 0.], residual=[0., .5]),
                         None, 0., study, .21)
    assert result["web"]["exceeded"] == result["residual"]["exceeded"] == 1
    assert result["residual"]["also_failed_web"] == 0


def test_half_turn_fit_recovers_asymmetric_profile_with_known_positive_rotation():
    from scripts.isolate_half_turn import phase_controls

    source = np.array([[-2., -1.], [2., -1.], [0., 3.], [-2., 1.]])
    theta = np.deg2rad(37.)
    rotated = (source[:, 0] + 1j*source[:, 1]) * np.exp(1j*theta)
    decoded = 1.015*np.column_stack((rotated.real, rotated.imag)) + [.1, -.2]
    fit, variants = phase_controls(source, decoded)
    assert [r["rotation_deg"] for r in fit["grid"]] == [37.]*3
    assert variants["fitted"] == pytest.approx(decoded)
    assert variants["residual"] == pytest.approx(source)


def test_full_turn_runs_join_across_seam_and_exclude_equality():
    from scripts.sweep_half_turn import summarize

    source = np.zeros(8)
    result = summarize(source, np.array([.4, .21, .3, 0., 0., 0., .5, .4]), 100., .21)
    assert result["exceeded"] == 4
    assert result["runs"] == [dict(first_deg=190., samples=1), dict(first_deg=10., samples=3)]
    assert result["peak"]["degrees"] == 10.
    assert summarize(source, source, 100., .21)["runs"] == []
    assert summarize(source, source+1, 100., .21)["runs"] == [dict(first_deg=100., samples=8)]


def test_refine_sector_crossing_zero_with_equality_and_invalid_baseline():
    from scripts.refine_roller_sectors import refine

    report = dict(samples=360, runs=[dict(first_deg=359., samples=3)])
    # The three failing samples are 359, 0 and 1 degrees.
    result = refine(report, lambda d: 2.5-abs(d-360), 1.)
    sector, = result["sectors"]
    assert sector["entry"]["lo_deg"] == 358.5
    assert sector["exit"]["hi_deg"] == 361.5
    assert result["total_deg"] == pytest.approx(3., abs=1/16384)
    with pytest.raises(ValueError, match="bracket"):
        refine(report, lambda d: 2., 1.)


def test_support_sweep_separates_shared_and_displaced_failures():
    from scripts.sweep_roller_rates import compare_curves

    result = compare_curves(np.zeros(4), np.array([.21, .5, 0., .25]),
                            np.array([.25, .3, 0., .21]), 7., .21)
    assert result["web"]["exceeded"] == result["registered"]["exceeded"] == 2
    assert result["both"] == result["web_only"] == result["registered_only"] == 1


def test_equal_support_rate_change_matches_reciprocal_travel():
    from scripts.sweep_half_turn import curve

    axes = np.array([[-.05, 0.], [0., 0.], [.05, 0.]])
    profiles = [np.array([[0., h]]) for h in (0., .15, 0.)]
    angles = [0., 20., 160., 180.]
    def sweep(rate, travel):
        return curve(profiles, axes, angles, dict(travel_mm=travel, offsets_deg=[0.]*3,
                                                 stiffness_ratios=[rate]*3))
    assert sweep(.9, .8) == pytest.approx(sweep(1., .8/.9))
    assert sweep(.9, .8)[0] < sweep(1.1, .8)[0]


def test_local_support_peak_can_exceed_a_passing_full_turn_grid(monkeypatch):
    from scripts import sweep_roller_rates as rates

    def curve(profiles, axes, angles, settings):
        return np.zeros_like(angles) if profiles[1] == "source" else .22-2*(angles-.1)**2

    monkeypatch.setattr(rates, "curve", curve)
    peak = dict(degrees=0., difference=.2)
    local = rates.check_peak([None, "source", None], "trial", None, {}, peak, .21)
    assert local["peak"]["degrees"] == pytest.approx(.1)
    assert local["peak"]["difference"] > .21 and local["first_deg"] > 0.
    with pytest.raises(ValueError, match="replay"):
        rates.check_peak([None, "source", None], "trial", None, {}, dict(peak, difference=.1), .21)


def test_soft_support_refinement_replays_coarse_control_and_finds_missed_peak(monkeypatch):
    from scripts import check_soft_roller_peaks as soft
    from scripts import sweep_roller_rates as rates

    def curve(profiles, axes, angles, settings):
        if profiles[1] == "source":
            return np.zeros_like(angles)
        return .22*np.exp(-((angles-.125)/.05)**2)

    monkeypatch.setattr(soft, "curve", curve)
    monkeypatch.setattr(rates, "curve", curve)
    angles = np.arange(5760)*.0625
    source = np.zeros_like(angles)
    baseline = dict(exceeded=0, peak=dict(difference=.22*np.exp(-6.25)))
    args = (["left", "source", "right"], "web", None, {}, angles, source)
    result = soft.refine(*args, baseline, .21)
    assert result["fine"]["exceeded"] == 1
    assert result["local"]["peak"]["degrees"] == pytest.approx(.125)
    with pytest.raises(ValueError, match="Coarse grid"):
        soft.refine(*args, dict(baseline, exceeded=1), .21)


def test_phase_majority_and_absolute_error_are_independent():
    from scripts.check_soft_roller_phase import summarize

    def row(command, share):
        return dict(command_deg=command, share=share, offsets_deg=(0.,)*3,
                    stiffness_ratios=(1.,)*3)
    ref = [row(1., .5), row(1., .6), row(2., .1)]
    trial = [row(1., .51), row(1., .5), row(2., .4)]
    result = summarize(ref, trial, .21)
    assert result["majority_gained"] == result["majority_lost"] == 1
    assert result["majority_commands_deg"] == [1.]
    assert result["exceeded"] == 1 and result["worst"]["command_deg"] == 2.
    trial[0]["command_deg"] = 3.
    with pytest.raises(ValueError, match="commands"):
        summarize(ref, trial, .21)


def test_interleaved_grids_preserve_phase_pairs_and_separate_overlapping_majorities():
    from scripts.check_uniform_roller_phase import interleaved

    def series(hits):
        return [dict(command_deg=j+.25, share=.51 if (j, offset) in hits else .35,
                     offsets_deg=(0., offset, 0.), stiffness_ratios=(1.,)*3)
                for j in range(8) for offset in (0., .5)]

    groups = interleaved(series(set()), series({(1, 0.), (5, .5)}),
                         series({(1, .5), (5, .5)}), .21)
    assert [g["start_deg"] for g in groups] == [.25, 1.25, 2.25, 3.25]
    assert [g["web"]["pairs"] for g in groups] == [4]*4
    assert [g["web"]["majority_gained"] for g in groups] == [0, 2, 0, 0]
    assert [g["both_majority"] for g in groups] == [0, 1, 0, 0]


def test_uniform_commands_cover_one_turn_without_duplicate_endpoint():
    from scripts.check_uniform_roller_phase import commands

    assert commands(0.) == list(range(360))
    assert commands(.25) == [j+.25 for j in range(360)]
    for invalid in (-.25, 1., float("nan")):
        with pytest.raises(ValueError, match="origin"):
            commands(invalid)


def test_registered_majority_edges_and_equivalent_roller_poses():
    from scripts.locate_roller_majorities import boundaries, distinct_poses

    # A majority straddling 0 degrees uses unwrapped endpoints.
    result = boundaries(lambda d: .5 + .02 - abs(d), 0.)
    assert result["entry"]["lo_deg"] <= -.02 <= result["entry"]["hi_deg"]
    assert result["exit"]["lo_deg"] <= .02 <= result["exit"]["hi_deg"]
    assert result["width_deg"] == pytest.approx(.04, abs=4e-7)
    with pytest.raises(ValueError, match="anchor"):
        boundaries(lambda d: .5, 0.)
    with pytest.raises(ValueError, match="within"):
        boundaries(lambda d: .6, 0.)
    def case(center, command, offset):
        return dict(center=center, command_deg=command, offsets_deg=[offset]*3)
    assert distinct_poses([case(7, 247, .5), case(10, 247, .5), case(10, 248, -.5)]) == 2


def test_fixed_middle_phase_controls_require_both_neighbors_and_bracket_onset():
    from scripts.isolate_roller_offsets import arrangements, contrast, onset

    poses = arrangements((10., 11., 11.5))
    assert poses == dict(synchronized=(11., 11., 11.), left_only=(10., 11., 11.),
                         right_only=(11., 11., 11.5), both=(10., 11., 11.5))
    result = contrast(dict(synchronized=.48, left_only=.49, right_only=.5, both=.52))
    assert result["needs_both"] and result["interaction"] == pytest.approx(.01)
    edge = onset(lambda x: .45 + .1*x)
    assert edge["low_scale"] <= .5 < edge["high_scale"]
    assert edge["low_share"] <= .5 < edge["high_share"]
    assert onset(lambda x: .51)["status"] == "already_majority"
    with pytest.raises(ValueError, match="transition"):
        onset(lambda x: .51 if .1 < x < .3 or x > .6 else .49)


def test_synchronized_majority_brackets_across_a_full_turn():
    from scripts.sweep_synchronized_rollers import majority

    def share(deg):
        return .5 + .1*np.cos(np.deg2rad(deg))
    report = majority(share(np.arange(0., 360., 45.)), share)
    assert report["above_half"] == 3
    assert report["peak_deg"] == 0.
    assert report["total_deg"] == pytest.approx(180., abs=.003)
    sector, = report["sectors"]
    assert sector["entry"]["lo_share"] <= .5 < sector["entry"]["hi_share"]
    assert sector["exit"]["hi_share"] <= .5 < sector["exit"]["lo_share"]
    assert majority(np.full(8, .5), share)["sectors"] == []
    with pytest.raises(ValueError, match="bracketing"):
        majority(np.full(8, .51), share)


def test_synchronized_rate_controls_find_both_threshold_directions():
    from scripts.check_synchronized_rates import ratios, transitions

    assert ratios("common", .9, 1.1) == [.9]*3
    assert ratios("middle", .9, 1.1) == [1.1, .9, 1.1]
    assert ratios("outer", .9, 1.1) == [.9, 1.1, .9]
    with pytest.raises(ValueError, match="Unknown"):
        ratios("other", .9, 1.1)
    for sign in (1., -1.):
        result = transitions(lambda k: .5 + sign*(k-1.), 1.075)
        edge, = result["edges"]
        assert edge["low"] <= 1. <= edge["high"]
        assert (edge["high_share"] > .5) == (sign > 0)
        assert result["baseline_share"] == pytest.approx(.5 + sign*.075)
    assert transitions(lambda k: .5, 1.1)["majority_count"] == 0


def test_local_synchronized_peak_wraps_and_flags_unresolved_endpoint():
    from scripts.check_synchronized_turns import local_peak

    def peak(deg):
        assert 0. <= deg < 360.
        return float(.5 - abs((deg+.02+180.) % 360.-180.))

    report = local_peak(peak, 0.)
    assert report["degrees"] == pytest.approx(359.98)
    assert report["share"] == pytest.approx(.5)
    assert not report["at_boundary"]
    assert local_peak(peak, 1.)["at_boundary"]


def test_exchanging_outer_stiffness_preserves_sum_and_detects_multiple_windows():
    from scripts.check_outer_imbalance import rates, window

    forward = rates(1.1, 1.01, .1)
    assert forward == pytest.approx(rates(1.1, 1.01, -.1)[::-1])
    assert sum(forward) == pytest.approx(sum(rates(1.1, 1.01, 0.)))
    result = window(lambda x: .55-abs(abs(x)-.2), 0.)
    assert len(result["edges"]) == 4
    assert result["total_deg"] == pytest.approx(.2, abs=1e-6)
    assert window(lambda x: .5, 0.)["above_half"] == 0
    with pytest.raises(ValueError, match="boundary"):
        window(lambda x: .6, 0.)


def test_peak_and_width_rankings_can_change_at_different_biases():
    from scripts.compare_roller_rankings import crossings

    rows = [dict(bias=b, peak=p, width=w)
            for b, p, w in [(.01, -1., -2.), (.02, -1., 1.), (.03, 2., 1.), (.04, -1., 1.)]]
    assert crossings(rows, "width") == [[.01, .02]]
    assert crossings(rows, "peak") == [[.02, .03], [.03, .04]]
    assert crossings(rows[:2], "peak") == []


def test_ranking_refinement_rejects_unresolved_maximum():
    from scripts.compare_roller_rankings import refine_peak

    report = refine_peak(lambda d: .51 - abs(d-247.5004), {"degrees": 247.5})
    assert report["peak_deg"] == pytest.approx(247.5004, abs=1e-10)
    assert report["peak_share"] == pytest.approx(.51)
    with pytest.raises(ValueError, match="Unresolved"):
        refine_peak(lambda d: d, {"degrees": 1.})


def test_matched_sector_refines_majority_but_preserves_empty_controls():
    from scripts.transfer_roller_rankings import sector

    hit = sector(lambda d: .55-.2*abs(d-1.1234), 1.)
    assert hit["peak_deg"] == pytest.approx(1.1234, abs=1e-9)
    assert hit["width_deg"] == pytest.approx(.5, abs=1e-6)
    empty = sector(lambda d: .5, 1.)
    assert empty["width_deg"] == 0. and "peak_share" not in empty
    with pytest.raises(ValueError, match="Truncated"):
        sector(lambda d: .6, 1.)
    with pytest.raises(ValueError, match="Multiple"):
        sector(lambda d: .6-abs(abs(d)-.5), 0.)


def test_full_triplet_majority_partitions_isolated_and_combined_changes():
    from scripts.check_triplet_transfer import compare

    angles = np.arange(5.)
    src = np.full(5, .5)
    mid = np.array([.6, .4, .7, .3, .6])
    outer = np.array([.4, .6, .7, .3, .4])
    web = np.array([.6, .6, .7, .8, .5])
    report = compare(angles, src, mid, outer, web)
    assert report["counts"] == dict(source=0, middle=3, neighbors=2, web=4)
    assert all(report[k] == 1 for k in ("middle_only", "neighbors_only", "either", "neither",
                                         "suppressed_middle"))
    assert report["peak"] == dict(degrees=3., source=.5, middle=.3, neighbors=.3, web=.8)
    with pytest.raises(ValueError, match="paired"):
        compare(angles, src, mid, outer[:-1], web)


def test_side_attribution_uses_strict_majority_in_both_directions():
    from scripts.isolate_triplet_sides import attribution

    assert attribution(.51, .5, True) == "left"
    assert attribution(.51, .5, False) == "right"
    assert attribution(.51, .52, True) == "either"
    assert attribution(.51, .52, False) == "both_required"
    assert attribution(.5, .5, True) == "both_required"
    assert attribution(.5, .5, False) == "either"


def test_three_profile_requirement_also_checks_each_outer_roller_alone():
    from scripts.isolate_triplet_sides import all_required

    trace = {f"{v:03b}": .5 for v in range(8)}
    trace["111"] = .51
    assert all_required(trace)
    trace["100"] = .52
    assert not all_required(trace)


def test_triplet_phase_separates_majority_loss_from_partial_reproduction():
    from scripts.check_triplet_phase import summarize

    zero = {f"{n:03b}": .5 for n in range(8)}
    full = {**zero, "111": .501}
    partial = {**full, "001": .502}
    report = summarize({(0, 0, 1): full, (1, 0, 0): partial, (0, -1, 0): zero})
    assert report == dict(required=1, partial_suffices=1, lost=1,
                          min_at_deg=(0, -1, 0), min_full=.5, max_full=.501)


def test_center_crossing_refines_both_directions_and_treats_half_as_a_tie():
    from scripts.check_triplet_crossing import screen

    report = screen(lambda x: .5 + (np.asarray(x) - 175.125) * (np.asarray(x) - 175.375))
    assert report["majorities"] == 26
    assert [t["from_majority"] for t in report["transitions"]] == [True, False]
    for transition, root in zip(report["transitions"], (175.125, 175.375)):
        lo, hi = transition["bounds_deg"]
        assert lo <= root <= hi and hi - lo < 1e-5
    assert screen(lambda x: np.full(len(x), .5))["majorities"] == 0
    with pytest.raises(ValueError, match="finite"):
        screen(lambda x: np.full(len(x), np.nan))


def test_three_vertex_solution_checks_contact_and_rejects_lift_off():
    from scripts.check_triplet_crowns import solve

    lanes = [np.array([[x, y], [x+1, y-.2]]) for x, y in [(-50., 0.), (0., .4), (50., 0.)]]
    result = solve(lanes, [1., 1., 1.], 1.)
    assert result["shares"] == pytest.approx([.2, .6, .2])
    assert result["runner_up_gap_mm"] == pytest.approx([.2]*3)
    with pytest.raises(ValueError, match="three-vertex"):
        solve(lanes, [1., 1., 1.], .2)


def test_three_vertex_solution_can_change_the_highest_vertex_under_pitch():
    from scripts.check_triplet_crowns import solve

    lanes = [np.array([[x, y], [x-2, y-.01]]) for x, y in [(-50., -1.), (0., 0.), (50., 1.)]]
    result = solve(lanes, [1., 1.1, .95], 1.4)
    assert result["indices"] == [1, 1, 1]
    assert result["shares"] == pytest.approx(reactions(lanes, 1.4, stiffness_ratios=[1., 1.1, .95])["shares"])


def test_coordinate_control_translates_each_profile_without_reshaping_it():
    from scripts.isolate_triplet_coordinates import align

    lanes = [np.array([[1., 2.], [4., -1.]]), np.array([[7., 8.], [9., 3.]])]
    active = [lane[0] for lane in lanes]
    target = [[5., 10.], [3., 4.]]
    lateral = align(lanes, active, target, (0, 1))
    height = align(lanes, active, target, (1, 0))
    for i, lane in enumerate(lanes):
        assert np.array_equal(lateral[i][0], [active[i][0], target[i][1]])
        assert np.array_equal(height[i][0], [target[i][0], active[i][1]])
        for output in (lateral[i], height[i]):
            assert np.array_equal(np.diff(output, axis=0), np.diff(lane, axis=0))
    with pytest.raises(ValueError):
        align(lanes[:1], active, target, (1, 1))


def test_fixed_height_shift_counts_unloaded_commands_and_strict_improvements():
    from scripts.check_fixed_crown_offset import summarize

    angles = np.array([22., 175., 180.])
    source = np.full(3, 1/3)
    raw = np.array([.17, .501, .5])
    fixed = np.array([0., .333, .5])
    report = summarize(angles, source, raw, fixed)
    assert report["improved"] == 1
    assert (report["above_half_before"], report["above_half_after"]) == (1, 0)
    assert (report["unloaded_before"], report["unloaded_after"]) == (0, 1)
    assert report["worst"]["degrees"] == 22.
    with pytest.raises(ValueError, match="paired"):
        summarize(angles, source, raw, fixed[:-1])


def test_center_offset_fit_minimizes_absolute_errors_and_favors_small_shifts():
    from scripts.fit_center_offset import select

    errors = np.array([[.1, -.1], [.03, .03], [.02, -.06]])
    assert select(errors, [-10, 0, 10]) == 1
    assert select(np.zeros_like(errors), [-10, 0, 10]) == 1
    assert select(errors[[2, 0, 1]], [10, -10, 0]) == 2
    with pytest.raises(ValueError, match="finite"):
        select(np.array([[np.nan]]), [0])
    with pytest.raises(ValueError, match="finite"):
        select(errors, [0])


def test_triplet_command_cover_preserves_seam_and_disjoint_load_peaks():
    from scripts.sample_triplet_commands import cover, runs

    assert runs(np.array([True, False, True, True, False, True])) == [[2, 3], [5, 0]]
    assert runs(np.ones(4, dtype=bool)) == [[0, 1, 2, 3]]
    assert runs(np.zeros(4, dtype=bool)) == []
    assert cover([], 6) == []
    assert cover([[5, 0], [0, 1], [2, 3, 4], [4, 5]], 6) == [0, 4]


def test_triplet_command_cover_matches_brute_force_for_circular_arcs():
    from itertools import combinations
    from scripts.sample_triplet_commands import cover

    arcs = [[(i+j) % 5 for j in range(length)] for i in range(5) for length in range(1, 6)]
    for family in combinations(arcs, 3):
        chosen = cover(family, 5)
        assert all(set(chosen).intersection(arc) for arc in family)
        assert not any(all(set(trial).intersection(arc) for arc in family)
                       for trial in combinations(range(5), len(chosen)-1))


def test_phase_schedule_separates_disappearing_intervals_from_sampling_misses():
    from scripts.check_command_phases import classify

    assert classify([719, 0, 1], {0}, [.51, .5, .52]) == ("missed", [719, 1])
    assert classify([719, 0, 1], {0}, [.5, .51, .5]) == ("detected", [])
    assert classify([719, 0, 1], {0}, [.49, .5, .4]) == ("absent", [])
    with pytest.raises(ValueError, match="finite"):
        classify([0], {0}, [np.nan])


def test_phase_rescan_separates_interior_and_adjacent_hits_across_zero():
    from scripts.rescan_command_phases import rescan

    def trial(peak):
        return rescan([719, 0], lambda angles: np.where(angles == peak, .501, .5))

    assert trial(359.95)["status"] == "interior"
    assert trial(.5)["status"] == "adjacent_grid"
    assert trial(.05)["status"] == "adjacent_fine"
    assert trial(2.)["status"] == "no_hit"
    with pytest.raises(ValueError, match="Original"):
        trial(0.)
    with pytest.raises(ValueError, match="consecutive"):
        rescan([1, 3], lambda x: x)


def test_phase_extension_credits_fixed_samples_and_handles_split_intervals():
    from scripts.extend_phase_schedule import augment, strongest_cover

    assert augment([{0, 2}, {1, 2}, {4, 7}], {4}) == [2]
    assert augment([{1}, {1, 3}], {1}) == []
    with pytest.raises(ValueError, match="Empty"):
        augment([set()], set())
    options = [{0: .51, 1: .55, 2: .53}, {1: .52, 2: .54}]
    assert strongest_cover(options, {0}) == [2]
    assert strongest_cover(options, {0, 1}) == []


def test_singleton_sensitivity_uses_connected_run_and_strict_threshold():
    from scripts.check_singleton_commands import local_window, guard_commands

    angles = np.arange(-5, 6)
    shares = np.where(abs(angles) <= 1, .501, .5)
    shares[0] = .51
    report = local_window(angles, shares)
    assert report["first_deg"] == -1 and report["last_deg"] == 1
    assert guard_commands(shares, radius=2, spacing=2)["added_steps"] == [-2, 2]
    assert guard_commands(shares, radius=1, spacing=2)["added_steps"] == []
    with pytest.raises(ValueError, match="missed"):
        guard_commands(np.pad(shares, 2), radius=2, spacing=4)
    with pytest.raises(ValueError, match="central"):
        local_window(angles, np.full(11, .5))


def test_independent_command_errors_can_lose_common_bias_coverage():
    from scripts.check_command_jitter import summarize

    report = summarize(np.array([[.5, .55, .6], [.7, .5, .5]]))
    assert report["common_missed"] == 0
    assert report["missed"] == 2 and report["samples"] == 9
    assert report["guaranteed_steps"] == 0 and report["first_miss_steps"] == [-1, 0]
    assert summarize(np.array([[.6, .6, .6], [.5, .5, .5]]))["guaranteed_steps"] == 1
    with pytest.raises(ValueError, match="finite"):
        summarize(np.array([[.5, np.nan, .6]]))


def test_angle_readback_rejects_a_code_straddling_the_half_load_boundary():
    from scripts.check_angle_readback import classify

    ticks = np.arange(5)
    src = np.full(5, .3)
    web = np.array([.5, .51, .52, .49, .48])
    exact = classify(ticks, src, web, 1, 0)
    assert exact["resolved"] == 5 and exact["resolved_misses"] == 3
    # Odd ticks round up, grouping ticks 1 and 2, then 3 and 4.
    assert classify(ticks, src, web, 2, 0)["resolved"] == 5
    shifted = classify(ticks-1, src, web, 2, 0)
    assert shifted["resolved"] == 1 and shifted["ambiguous_reads"] == 2
    noisy = classify(ticks, src, web, 1, 1)
    assert noisy["resolved"] == 0 and noisy["min_gap"] == pytest.approx(.18)
    with pytest.raises(ValueError, match="paired"):
        classify(ticks, src, web[:-1], 1, 0)


def test_load_readback_extremes_match_all_eight_sensor_signs():
    from itertools import product
    from scripts.check_load_readback import bounds, screen

    loads = np.array([[.26, .5001, .2399], [.31, .42, .27]])
    e = .001
    observed = loads[:, None, :] + np.array(list(product((-e, e), repeat=3)))
    fractions = observed[:, :, 1] / observed.sum(axis=2)
    low, high = bounds(loads, e)
    assert low == pytest.approx(fractions.min(axis=1))
    assert high == pytest.approx(fractions.max(axis=1))
    report = screen(np.array([0, 10]), np.full((2, 3), 1/3), loads, e)
    assert report["resolved"] == 1 and report["separated"] == 2
    with pytest.raises(ValueError, match="above"):
        bounds(loads, .24)


def test_load_readback_treats_a_tie_as_no_majority_and_overlap_as_unresolved():
    from scripts.check_load_readback import screen

    tied = np.array([[.25, .5, .25]])
    r = screen(np.array([0]), tied, tied, 0)
    assert r == dict(resolved=1, separated=0, min_gap=0.)


def test_readback_requires_separation_across_unknown_phase_assignments():
    from scripts.check_phase_readback import separation

    ticks = np.array([0, 1, 20])
    source = np.array([[.3, .3, .31], [.45, .4, .34]])
    web = np.array([[.4, .41, .46], [.5, .51, .52]])
    assert np.all(web > source)
    report = separation(ticks, source, web)
    assert report["separated"] == 1
    assert report["worst"]["source_phase"] == 1 and report["worst"]["web_phase"] == 0
    assert report["worst"]["gap"] == pytest.approx(-.05)
    with pytest.raises(ValueError, match="paired"):
        separation(ticks, source[:, :1], web)


def test_discrete_intervals_can_separate_despite_overlapping_outer_bounds():
    from scripts.check_discrete_readback import evaluate

    ticks = np.array([0])
    src = np.array([[.3], [.5]])
    gap = evaluate(ticks, src, np.array([[.4], [.6]]), .001)
    assert gap["ambiguous_angles"] == 0 and gap["witness"]["gap"] > 0
    swapped = evaluate(ticks, src, src[::-1], .001)
    assert swapped["ambiguous_angles"] == 1 and swapped["matched_phase_overlaps"] == 0
    assert swapped["matched_gap"] > 0
    assert evaluate(ticks, src, src, 0.)["matched_phase_overlaps"] == 1


def test_nearest_interval_search_matches_all_pairs():
    from scripts.check_discrete_readback import closest

    rng = np.random.default_rng(400)
    for e in (0., .0005, .01):
        a, b = rng.uniform(.2, .6, (2, 37))
        gap, i, j = closest(a, b, e)
        grid = np.maximum.outer(a, b)
        grid = (grid-e)/(1+e) - (np.minimum.outer(a, b)+e)/(1-e)
        assert gap == grid.min() == grid[i, j]


def test_outer_phase_resolution_uses_both_coordinates_and_closed_intervals():
    from scripts.check_phase_resolution import threshold

    source = np.array([[.3], [.4]])
    web = np.array([[.6], [.3]])
    phases = np.array([[0., 0.], [8., -10.]])
    case, = threshold(np.array([0]), source, web, 0., phases)["limits"]
    assert case["pairs"] == 1
    assert (case["left_deg"], case["right_deg"], case["both_deg"]) == (4., 5., 5.)
    assert case["shared_readback_deg"] == [4., -5.]
    clear, = threshold(np.array([0]), source, web + .01, 0., phases)["limits"]
    assert clear == dict(code_deg=0., pairs=0)
    with pytest.raises(ValueError, match="paired"):
        threshold(np.array([0]), source, web, 0., phases[:1])


def test_mixed_neighbor_phase_grid_has_complete_nested_prefixes():
    from scripts.check_phase_resolution import mixed_grid

    shifts = mixed_grid([(0., 0.), (-2., 2.), (5., -5.)])
    assert len(shifts) == len(set(shifts)) == 25
    assert set(shifts[:9]) == {(x,y) for x in (-2,0,2) for y in (-2,0,2)}
    assert (2., -5.) in shifts[9:]


def test_three_force_readings_can_reject_a_middle_share_match():
    from scripts.check_force_channels import minimum_error

    a = np.array([[.3, .4, .3], [.2, .5, .3]])
    b = np.array([[.5, .4, .1], [.21, .5, .29]])
    r = minimum_error(a, b)
    assert (r["source"], r["web"]) == (1, 1)
    assert r["error"] == pytest.approx(.005)
    assert r["shared"] == pytest.approx([.205, .5, .295])
    assert minimum_error(a, a)["error"] == 0.
    with pytest.raises(ValueError, match="finite"):
        minimum_error(a, np.array([[.2, .8, np.nan]]))


def test_load_scaling_rebalances_contacts_in_reference_force_units():
    from scripts.check_force_channels import scaled_forces

    lanes = [np.array([[x, y]]) for x, y in [(-50., 0.), (0., .4), (50., 0.)]]
    settings = dict(travel_mm=1., stiffness_ratios=[1., 1., 1.])
    assert scaled_forces(lanes, settings, .2) == pytest.approx([0., .2, 0.])
    assert scaled_forces(lanes, settings, 1.3) == pytest.approx([.3, .7, .3])


def test_continuous_force_match_inside_segment_and_contact_guard():
    from scripts.check_force_segments import closest, segment

    a = np.array([[.2, .2, .2], [.4, .4, .4]])
    b = np.array([[.3, .3, .3], [.35, .4, .35]])
    u, v, error = closest(a, b)
    assert (u, v, error) == pytest.approx((.5, 0., 0.))
    lanes = [np.array([[x, y]]) for x, y in [(-50., 0.), (0., .4), (50., 0.)]]
    settings = dict(travel_mm=1., stiffness_ratios=[1., 1., 1.])
    with pytest.raises(ValueError, match="Contact change"):
        segment(lanes, settings, (.2, 1.3))
    ends = segment(lanes, settings, (.7, 1.3))
    assert np.mean(ends, axis=0) == pytest.approx([.2, .6, .2])


@pytest.mark.parametrize("archive", ["force-adjacent","force-upper","force-precision","force-offsets","force-differential","force-matched"])
def test_adjacent_code_witnesses_replay_under_actual_load(archive):
    import json
    from pathlib import Path

    def read(key):
        return json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai" /
                           f"workcell-web-400-{key}.json").read_text())

    hulls = read("roller-hulls")
    axes = np.asarray(read("roller-width")["axes_xy_m"])
    phases = read("phase-mixed")["neighbor_shifts_deg"]
    plan = read("phase-readback")
    settings = plan["settings"]
    rows = read(archive)
    if archive == "force-matched":
        assert [r["matched"] for r in rows] == ["phase"]*2+["phase_and_angle"]*2+["nominal"]*2
        assert [r["contrast"] for r in rows] == ["outer","all"]*3
        for row in rows:
            a,b = row["source"],row["web"]
            assert a["phase"] == b["phase"]
            if row["matched"] != "phase":
                assert a["angle_deg"] == b["angle_deg"]
            if row["matched"] == "nominal":
                assert a["load_ratio"] == b["load_ratio"] == 1.
        for group in (rows[::2],rows[1::2]):
            assert all(a["error"] <= b["error"]+1e-10 for a,b in zip(group,group[1:]))
    elif archive == "force-differential":
        assert [r["contrast"] for r in rows] == ["outer","all"]
        assert rows[0]["error"] == 0 < rows[1]["channel_error"] < rows[1]["error"]
    elif archive == "force-offsets":
        assert [r["common_fraction"] for r in rows] == [0.,.01,.05,.1,.25,.5,.75]
        assert all(a["error"] <= b["error"] for a,b in zip(rows,rows[1:]))
        assert rows[0]["error"] == pytest.approx(read("force-precision")[-1]["error"])
    elif archive == "force-precision":
        assert [r["radius_mdeg"] for r in rows] == list(range(5))
        assert all(a["error"] >= b["error"] for a,b in zip(rows,rows[1:]))
        assert rows[1]["error"] > .00057 >= rows[2]["error"]
    else:
        assert len(rows) == 3
    assert min(rows, key=lambda r:r["error"])["error"] < read("force-segments")["error"]
    for row in rows:
        center = row["center"]
        base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"] == center)
        forces = []
        for side,profile in (("source","source"),("web","decoded")):
            w = row[side]
            assert abs(w["angle_deg"]-row["command_deg"]) <= .025000001
            assert abs(w["angle_deg"]-row["code_deg"]) <= row.get("radius_mdeg",4)/1000 + 1e-9
            left,right = phases[w["phase"]]
            lanes = []
            for i,offset in enumerate(np.asarray(base)+[left,0,right],center-1):
                a = np.radians(w["angle_deg"]+offset)
                c,s = np.cos(a),np.sin(a)
                lanes.append(np.asarray(hulls[profile]["xy_mm"][i]) @ [[c,s],[-s,c]]
                             + 1000*(axes[i]-axes[center]))
            scale = w["load_ratio"]
            assert row["load_limits"][0] <= scale <= row["load_limits"][1]
            r = reactions(lanes, settings["travel_mm"]*scale,
                          stiffness_ratios=settings["stiffness_ratios"])
            forces.append(scale*np.array(r["shares"]))
            assert forces[-1] == pytest.approx(w["forces"],abs=1e-9)
        delta = forces[0]-forces[1]
        independent = 1-row.get("common_fraction",0)
        # A shared zero shift cannot reduce the channel-to-channel span.
        if row.get("contrast") == "outer":
            threshold = abs(delta[0]-delta[2])/4
        elif row.get("contrast") == "all":
            threshold = np.ptp(delta)/4
        else:
            threshold = max(max(abs(delta))/2, np.ptp(delta)/(4*independent))
        assert threshold == pytest.approx(row["error"],abs=1e-9)


def test_common_zero_offset_covers_equal_shifts_but_not_opposing_channels():
    from scripts.check_force_segments import closest

    a = np.full((2,3),.3)
    assert closest(a,a+.02,.75)[2] == pytest.approx(.01)
    assert closest(a,a+[.02,0,-.02],.75)[2] == pytest.approx(.04)
    with pytest.raises(ValueError,match="common fraction"):
        closest(a,a,1.)


def test_profile_substitution_replays_the_matched_outer_ambiguity():
    import json
    from pathlib import Path
    from scripts.check_roller_substitution import study

    data = Path(__file__).resolve().parents[1] / "docs/physical_ai"
    result = study(data)
    archive = json.loads((data / "workcell-web-400-roller-substitution.json").read_text())
    assert len(result["rows"]) == 8
    for row,record in zip(result["rows"],archive["rows"]):
        assert row["web_rollers"] == record["web_rollers"]
        assert row["matching_phases"] == record["matching_phases"]
        assert row["anchor_middle_change"] == pytest.approx(record["anchor_middle_change"],abs=1e-9)
        if row["worst_phase"] is None:
            assert not row["matching_phases"]
            continue
        assert row["worst_phase"] in row["matching_phases"]
        forces = row["worst_forces"]
        delta = np.subtract(forces["mixed"],forces["source"])
        assert abs(delta.sum()) < 1e-9
        assert abs(delta[0]-delta[2]) <= 4*result["channel_error"]
        assert abs(delta[1]) == pytest.approx(record["max_hidden_middle_change"],abs=1e-9)
    assert result["rows"][-1]["max_hidden_middle_change"] > .07


def test_persistence_runs_and_independent_worst_angle_replay():
    import json
    from pathlib import Path
    from scripts.check_roller_persistence import runs

    assert runs(np.arange(6),[True,True,False,True,False,True]) == [[0,1],[3,3],[5,5]]
    assert runs(np.arange(2),[False,False]) == []
    def read(key):
        return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai"/
                           f"workcell-web-400-{key}.json").read_text())
    result = read("roller-persistence")
    assert sum(row["matches"] for row in result["rows"]) == result["outer_matches"] == 306
    assert result["full_matches"] == 0
    row = max(result["rows"],key=lambda r:abs(r["middle_change"]))
    assert row["runs_deg"] == [[22.645,22.695]]
    plan,hulls = read("phase-readback"), read("roller-hulls")
    axes = np.array(read("roller-width")["axes_xy_m"])
    center = result["center"]
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==center)
    left,right = read("phase-mixed")["neighbor_shifts_deg"][row["phase"]]
    for key,side in (("source","source"),("decoded","web")):
        lanes = []
        for index,shift in enumerate([left,0,right]):
            j = center+index-1
            theta = np.radians(row["worst_angle_deg"]+base[index]+shift)
            c,s = np.cos(theta),np.sin(theta)
            lanes.append(np.array(hulls[key]["xy_mm"][j]) @ [[c,s],[-s,c]]+1000*(axes[j]-axes[center]))
        replay = reactions(lanes,plan["settings"]["travel_mm"],stiffness_ratios=plan["settings"]["stiffness_ratios"])
        assert replay["shares"] == pytest.approx(row[side],abs=1e-9)
    delta = np.subtract(row["web"],row["source"])
    assert abs(delta[0]-delta[2])/4 <= result["channel_error"] < np.ptp(delta)/4
    assert delta[1] == pytest.approx(row["middle_change"]) and delta[1] > .073


def test_persistent_outer_bias_requires_jitter_and_replays_joint_budget():
    import json
    from pathlib import Path
    from scipy.optimize import linprog
    from scripts.check_roller_bias import split_error, study

    assert split_error([-.004,.004],.001)["jitter_per_channel"] == .001
    assert split_error([.004,.004],.001)["jitter_per_channel"] == 0
    assert split_error([.00401],.001) is None
    with pytest.raises(ValueError):
        split_error([],0)
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    replay = study(data)
    archive = json.loads((data/"workcell-web-400-roller-bias.json").read_text())
    assert len(replay["rows"]) == len(archive["rows"]) == 6
    for row,reference in zip(replay["rows"],archive["rows"]):
        assert row["phase"] == reference["phase"]
        d = np.array(row["web_minus_source_outer_difference"])
        assert d == pytest.approx(reference["web_minus_source_outer_difference"],abs=1e-9)
        # Express d/4 as a constant correction plus a bounded residual.
        # Scale to micro-units to avoid absolute LP tolerances near zero.
        scale = 1e6
        budget = replay["channel_error"]*scale
        constraints = [[1,-1],[-1,-1]]*len(d)+[[1,1],[-1,1]]
        rhs = [s*x*scale/4 for x in d for s in (1,-1)]+[budget,budget]
        lp = linprog([0,1],constraints,rhs,bounds=[(None,None),(0,None)])
        assert lp.success and lp.fun > 0
        assert lp.fun/scale == pytest.approx(row["jitter_per_channel"],abs=1e-11)
        assert max(abs(d/4-row["bias_per_channel"])) <= row["jitter_per_channel"]+1e-15


def test_bounded_drift_distinguishes_time_trend_from_return_pass():
    from pathlib import Path
    from scripts.check_roller_drift import fit, study

    assert fit([-3,1,5],[-1,0,1],5,4)["jitter_ppm"] == pytest.approx(0.)
    assert fit([-3,1,5],[-1,0,1],5,2)["jitter_ppm"] == pytest.approx(2.)
    assert fit([-3,5,-3],[-1,0,1],5,4)["jitter_ppm"] == pytest.approx(4.)
    with pytest.raises(ValueError):
        fit([0,1],[-1,2],5,4)
    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    import json
    archive = json.loads((data/"workcell-web-400-roller-bias.json").read_text())
    jitter = {r["phase"]:r["jitter_per_channel"]*1e6 for r in archive["rows"]}
    for row in study(data)["rows"]:
        span = jitter[row["phase"]]
        assert row["round_trip"]["jitter_ppm"] == pytest.approx(span,abs=1e-8)
        assert row["endpoints"]["jitter_ppm"] == pytest.approx(max(0,span-row["max_half_swing_ppm"]),abs=1e-8)
        assert row["forward"]["jitter_ppm"]+1e-8 >= row["endpoints"]["jitter_ppm"]


def test_three_reading_reversal_minimum_travel_and_setting_error():
    import json
    from itertools import combinations
    from pathlib import Path
    from scripts.check_roller_reversal import study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    baseline = json.loads((data/"workcell-web-400-roller-bias.json").read_text())
    traces = np.array([row["web_minus_source_outer_difference"] for row in baseline["rows"]])*250000
    angles = baseline["angles_deg"]
    report = study(data)
    for case in report["cases"]:
        t = case["threshold_ppm"]
        target = np.ptp(traces,axis=1)/2 > t
        i,j,k = case["indices"]
        assert i == k
        assert j-i == min(b-a for a,b in combinations(range(len(angles)),2)
                          if np.array_equal(abs(traces[:,a]-traces[:,b])/2>t,target))
    target = np.ptp(traces,axis=1)/2 > 10
    for case in report["setting_cases_at_10_ppm"]:
        r = case["radius_mdeg"]
        if case["angles_deg"] is None:
            assert max(0,min(case["best_guaranteed_ppm"][i] for i in np.flatnonzero(target))) <= 10
            continue
        a,b,_ = map(angles.index,case["angles_deg"])
        for y in traces[target]:
            first = y[a-r:a+r+1]
            turn = y[b-r:b+r+1]
            residual = abs((first[:,None,None]+first[None,None,:])/2-turn[None,:,None])/2
            assert residual.min() > 10


@pytest.mark.parametrize("sample,step", [("holdout",.25),("confirm",.125)])
def test_reversal_holdout_disjoint_pairs_and_symmetric_trace_bounds(sample,step):
    import json
    from pathlib import Path
    from scripts.check_reversal_holdout import holdout

    def read(key):
        return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai"/
                           f"workcell-web-400-{key}.json").read_text())

    ref = read("reversal-"+sample)
    plan = next(p for p in read("roller-reversal")["cases"] if p["threshold_ppm"]==10.)
    pairs = holdout(read("phase-mixed")["neighbor_shifts_deg"],[r["phase"] for r in plan["rows"]],step)
    assert len(ref["rows"]) == len(pairs) == 48
    assert ref["angles_deg"] == plan["angles_deg"]
    misses = []
    for row,pair in zip(ref["rows"],pairs):
        assert row["phase_deg"] == list(pair)
        y = np.array(row["outer_ppm"])
        for key,series in (("full",y),("short",y[plan["indices"]]),("wide",y[[0,-1]])):
            # At symmetric times, averaging the two visits cancels linear drift.
            exceeds = max(abs(series))>500 or np.ptp(series)/2>10
            assert row[key]["separated"] == exceeds
        if not row["agreement"]:
            assert row["full"]["separated"] and not row["short"]["separated"]
            misses.append(pair)
        assert row["wide"]["separated"] == row["full"]["separated"]
    if sample=="holdout":
        assert misses == [(-14.75,5.25),(-15.,7.25)]
    else:
        assert len(misses)==1


def test_endpoint_setting_witnesses_replay_and_nested_error_windows():
    import json
    from pathlib import Path
    from scripts.check_reversal_setting import first_match, study

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    assert first_match(np.array([0.,21.,0.]),0,500.,30.,10.) is not None
    assert first_match(np.array([0.,21.]),0,500.,30.,10.) is None
    for group in study(data):
        counts = group["guaranteed"]
        assert counts == sorted(counts,reverse=True)
        assert counts[0] == group["full_separated"]
        archive = json.loads((data/f"workcell-web-400-reversal-{group['sample']}.json").read_text())
        traces = {tuple(row["phase_deg"]):np.array(row["outer_ppm"]) for row in archive["rows"]}
        for w in group["losses"]:
            y = traces[tuple(w["phase_deg"])][w["indices"]]
            bias,drift = w["bias_ppm"],w["half_swing_ppm"]
            residual = max(abs(y-bias-drift*np.array([-1.,0.,1.])))
            assert residual <= 10+1e-9 and abs(drift)<=30
            assert abs(bias)+abs(drift)+residual <= 500+1e-9
        assert counts[1] == (40 if group["sample"]=="holdout" else 32)


def test_middle_channel_thresholds_and_endpoint_witnesses():
    import json
    from pathlib import Path
    from scripts.check_middle_readout import errors

    def read(key):
        return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai"/
                           f"workcell-web-400-{key}.json").read_text())

    assert errors(np.array([-.03,.06,-.03]))["outer"] == 0
    records = read("middle-readout")
    rows = [r for sample in records for r in sample["rows"] if not r["matched"]]
    assert sum(r["comparisons"] for r in rows if r["readout"]=="outer") == 42930
    assert sum(r["ambiguous"] for r in rows if r["readout"]=="outer") == 12688
    assert not any(r["ambiguous"] for r in rows if r["readout"]!="outer")
    hulls,plan = read("roller-hulls"),read("phase-readback")
    axes = np.array(read("roller-width")["axes_xy_m"])
    center = records[0]["center"]
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==center)
    for row in rows:
        left,right = row["phase_deg"]
        for key,side in (("source","source"),("decoded","web")):
            lanes = []
            for idx,shift in enumerate([left,0,right]):
                j = center+idx-1
                t = np.radians(row[side+"_angle_deg"]+base[idx]+shift)
                c,s = np.cos(t),np.sin(t)
                lanes.append(np.array(hulls[key]["xy_mm"][j]) @ [[c,s],[-s,c]]+1000*(axes[j]-axes[center]))
            v = reactions(lanes,plan["settings"]["travel_mm"],stiffness_ratios=plan["settings"]["stiffness_ratios"])
            assert v["shares"] == pytest.approx(row[side],abs=1e-9)
        delta = np.subtract(row["web"],row["source"])
        assert errors(delta)[row["readout"]] == pytest.approx(row["minimum_error"],abs=1e-10)


def test_neighbor_phase_overlap_radius_and_archived_force_witnesses():
    import json
    from pathlib import Path
    from scripts.check_readout_phase import compare
    from scripts.check_middle_readout import errors

    a = np.array([[[.25,.25,.5]],[[.375,.375,.25]]])
    b = a[::-1]
    result = compare(a,b,np.array([[-2.,0.],[4.,1.]]),np.array([0.]),0.)
    assert result["all_pairs"]["radius_deg"] == 3.
    assert result["left_middle"]["radius_deg"] == 0
    def read(key):
        return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai"/
                           f"workcell-web-400-{key}.json").read_text())
    archive = read("readout-phase")
    hulls,plan = read("roller-hulls"),read("phase-readback")
    axes = np.array(read("roller-width")["axes_xy_m"])
    center = archive["center"]
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==center)
    for row in archive["rows"]:
        assert row["results"]["all_pairs"] is None
        for key in ("outer","left_middle","middle_right"):
            w = row["results"][key]
            for tag,shape in (("source","source"),("web","decoded")):
                left,right = w[tag+"_phase_deg"]
                assert max(abs(np.array([left,right])-w["common_phase_deg"])) == w["radius_deg"]
                lanes = []
                for i,shift in enumerate([left,0,right]):
                    j = center+i-1
                    t = np.radians(w[tag+"_deg"]+base[i]+shift)
                    c,s = np.cos(t),np.sin(t)
                    lanes.append(np.array(hulls[shape]["xy_mm"][j]) @ [[c,s],[-s,c]]+1000*(axes[j]-axes[center]))
                result = reactions(lanes,plan["settings"]["travel_mm"],stiffness_ratios=plan["settings"]["stiffness_ratios"])
                assert result["shares"] == pytest.approx(w[tag],abs=1e-9)
            assert errors(np.subtract(w["web"],w["source"]))[key] <= archive["channel_error"]


def test_asymmetric_phase_frontier_matches_exhaustive_pairs_and_symmetric_bounds():
    import json
    from pathlib import Path
    from scripts.check_readout_phase import frontier
    from scripts.check_middle_readout import errors

    rng = np.random.default_rng(401)
    a,b = rng.random((2,7,3,3))
    phases = rng.integers(-6,7,(7,2))
    result = frontier(a,b,phases,np.arange(3),.015)
    for mode,points in result.items():
        candidates = {tuple(abs(phases[i]-phases[j])/2)
                      for i in range(7) for j in range(7)
                      if any(errors(x-y)[mode]<=.015 for x in a[i] for y in b[j])}
        expected = {p for p in candidates if not any(q!=p and q[0]<=p[0] and q[1]<=p[1] for q in candidates)}
        assert {(p["left_deg"],p["right_deg"]) for p in points} == expected

    folder = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    def read(key):
        return json.loads((folder/f"workcell-web-400-{key}.json").read_text())
    for row,base in zip(read("phase-frontier")["rows"],read("readout-phase")["rows"]):
        for mode,points in row["results"].items():
            if not points:
                assert base["results"][mode] is None
                continue
            assert min(max(p["left_deg"],p["right_deg"]) for p in points)==base["results"][mode]["radius_deg"]
            for p in points:
                radii = abs(np.subtract(p["source_phase_deg"],p["web_phase_deg"]))/2
                assert radii.tolist()==[p["left_deg"],p["right_deg"]]
                assert errors(np.subtract(p["source"],p["web"]))[mode]<=.0005


@pytest.mark.parametrize("archive",["phase-load","phase-load-13"])
def test_phase_load_readout_extrema_replay_at_independent_loads(archive):
    import json
    from pathlib import Path
    from scripts.check_middle_readout import errors

    def read(key):
        return json.loads((Path(__file__).resolve().parents[1]/"docs/physical_ai"/
                           f"workcell-web-400-{key}.json").read_text())

    record = read(archive)
    plan,hulls = read("phase-readback"),read("roller-hulls")
    center = record["center"]
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==center)
    axes = np.array(read("roller-width")["axes_xy_m"])
    for row in record["rows"]:
        bounds = np.array(row["bounds_deg"])
        for mode,w in row["results"].items():
            assert np.all(abs(np.subtract(w["source"]["phase_deg"],w["web"]["phase_deg"]))<=2*bounds)
            for tag,shape in (("source","source"),("web","decoded")):
                v = w[tag]
                assert v["load_ratio"] in row["scales"]
                left,right = v["phase_deg"]
                lanes = []
                for i,shift in enumerate([left,0,right]):
                    j = center+i-1
                    t = np.radians(v["angle_deg"]+base[i]+shift)
                    c,s = np.cos(t),np.sin(t)
                    lanes.append(np.array(hulls[shape]["xy_mm"][j]) @ [[c,s],[-s,c]]+1000*(axes[j]-axes[center]))
                load = v["load_ratio"]
                eq = reactions(lanes,load*plan["settings"]["travel_mm"],stiffness_ratios=plan["settings"]["stiffness_ratios"])
                assert np.array(eq["shares"])*load == pytest.approx(v["forces"],abs=1e-9)
            assert errors(np.subtract(w["web"]["forces"],w["source"]["forces"]))[mode] == pytest.approx(w["error"],abs=1e-12)
        if center==13:
            assert all(w["error"]<=record["channel_error"] for w in row["results"].values())
        else:
            assert row["results"]["left_middle"]["error"] > record["channel_error"]
            assert (row["results"]["middle_right"]["error"] > record["channel_error"]) == (bounds[0]==1)



def test_locked_roller_group_distinguishes_absolute_and_relative_readings():
    import json
    from pathlib import Path
    from scripts.check_middle_readout import errors

    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/workcell-web-400-phase-locked-13.json"
    record = json.loads(path.read_text())
    assert record["center"]==13 and record["phase_count"]==265
    assert [r["results"]["all_pairs"]["matches"] for r in record["rows"]]==[9,10]
    for row in record["rows"]:
        assert row["results"]["absolute"]["matches"]==0
        for mode,w in row["results"].items():
            delta = np.subtract(w["web"],w["source"])
            threshold = abs(delta).max()/2 if mode=="absolute" else errors(delta)[mode]
            assert threshold==pytest.approx(w["error"],abs=1e-12)
            assert (threshold<=record["channel_error"])==(w["matches"]>0)


def test_restoring_right_roller_relocates_ambiguous_settings():
    import json
    from pathlib import Path

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    def read(name):
        return json.loads((data/f"workcell-web-400-{name}.json").read_text())
    record = read("swaps-13")
    rows = record["rows"]
    assert len({(*r["phase_deg"],r["angle_deg"]) for r in rows})==len(rows)==19
    assert record["overlaps"]=={k:sum(r["errors"][k]<=record["channel_error"] for r in rows)
                                 for k in rows[0]["errors"]}
    assert record["overlaps"]["WWS"]==0
    control = record["right_restored"]
    assert control["by_window"]==[981,977]
    hulls,plan = read("roller-hulls"),read("phase-readback")
    axes = np.array(read("roller-width")["axes_xy_m"])
    base = next(r["base_offsets_deg"] for r in plan["results"] if r["center"]==13)
    settings = plan["settings"]
    def forces(row,mask,ratios=settings["stiffness_ratios"]):
        left,right = row["phase_deg"]
        lanes = []
        for k,(m,shift) in enumerate(zip(mask,(left,0,right))):
            profile = hulls["source" if m=="S" else "decoded"]["xy_mm"][12+k]
            theta = np.radians(row["angle_deg"]+base[k]+shift)
            z = np.array(profile) @ np.array([1,1j])*np.exp(1j*theta)
            lanes.append(np.column_stack((z.real,z.imag))+1000*(axes[12+k]-axes[13])-[row.get("shift_mm",0),0])
        return np.array(reactions(lanes,settings["travel_mm"],stiffness_ratios=ratios)["shares"])

    for row in [*rows,control["minimum"]]:
        reference = forces(row,"SSS")
        for mask,value in (row["errors"] if "errors" in row else {"WWS":row["error"]}).items():
            delta = forces(row,mask)-reference
            assert (max(delta)-min(delta))/4==pytest.approx(value,abs=1e-10)

    for mask,report in read("peaks-13")["comparisons"].items():
        for row in report["extrema"]:
            a,b = forces(row,"SSS"),forces(row,mask)
            assert a==pytest.approx(row["source"],abs=1e-9)
            assert b==pytest.approx(row["candidate"],abs=1e-9)
            metric = ["left","middle","right","peak"].index(row["metric"])
            delta = max(b)-max(a) if metric==3 else b[metric]-a[metric]
            assert delta==pytest.approx(row["delta"],abs=1e-9)

    sweep = read("peak-stiffness-13")
    assert len({tuple(r["ratios"]) for r in sweep["rows"]})==27
    assert sum(r["web_only_over_40"] for r in sweep["rows"])==sweep["matched_count"]==1377
    assert sweep["max_source"]<.4<sweep["min_web"]
    for key in ("minimum","maximum","independent_minimum"):
        witness = dict(sweep[key],phase_deg=sweep["phase_deg"])
        a = forces(witness,"SSS",witness["source_k"])
        b = forces(witness,"WWW",witness["web_k"])
        assert a==pytest.approx(witness["source"],abs=1e-9)
        assert b==pytest.approx(witness["web"],abs=1e-9)
        assert max(b)-max(a)==pytest.approx(witness["delta"],abs=1e-9)

    local = read("local-peak-13")
    rows = local["rows"]
    assert len({tuple(row["phase_deg"]) for row in rows})==81
    assert sum(row["crossings"] for row in rows)==6537
    assert max(row["max_source"] for row in rows)<min(row["min_web"] for row in rows)<.4
    for row in rows:
        a = forces(row,"SSS",row["ratios"])
        b = forces(row,"WWW",row["ratios"])
        assert a==pytest.approx(row["source"],abs=1e-9)
        assert b==pytest.approx(row["web"],abs=1e-9)
        assert max(b)-max(a)==pytest.approx(row["minimum_delta"],abs=1e-9)
        left,right = row["phase_deg"]
        if abs(left+.5)<=.5 and abs(right+15)<=.5:
            assert row["crossings"]==local["per_phase"]==81

    opposite = read("opposite-peak-13")["rows"]
    assert {tuple(r["phase_deg"]) for r in opposite}=={tuple(-v for v in r["phase_deg"]) for r in rows}
    assert sum(r["crossings"] for r in opposite)==6280
    for row in opposite:
        a = forces(row,"SSS",row["ratios"])
        b = forces(row,"WWW",row["ratios"])
        assert a==pytest.approx(row["source"],abs=1e-9)
        assert b==pytest.approx(row["web"],abs=1e-9)
        assert max(b)-max(a)==pytest.approx(row["minimum_delta"],abs=1e-9)
        assert 0<row["minimum_delta"]<=row["maximum_delta"]
        assert row["decreases"]==row["reverse"]==row["both_over"]==0

    offset = read("platen-offset-13")
    assert min(offset["adjacent_clearance_lower_mm"].values())>1.98
    assert sum(r["web_only"] for r in offset["rows"])==1132
    for key in ("smallest_change","largest_change"):
        case = dict(offset[key],angle_deg=offset["angle_deg"])
        a,b = forces(case,"SSS"),forces(case,"WWW")
        assert a==pytest.approx(case["source"],abs=1e-9)
        assert b==pytest.approx(case["web"],abs=1e-9)
        assert max(b)-max(a)==pytest.approx(case["delta"],abs=1e-9)

    turn = read("platen-turn-13")
    assert turn["phase_deg"]==offset["largest_change"]["phase_deg"]
    assert turn["source"]["majority_count"]==0 and turn["web"]["majority_count"]==10
    for label,mask in [("source","SSS"),("web","WWW")]:
        result = turn[label]
        assert result["adjacent_gap_lower_mm"]>3
        assert forces(dict(turn,angle_deg=result["peak_deg"]),mask)==pytest.approx(result["peak_loads"],abs=1e-9)
        for edge in result["transitions"]:
            shares = [forces(dict(turn,angle_deg=t),mask)[2] for t in edge["bracket_deg"]]
            assert shares==pytest.approx(edge["right_share"],abs=1e-9)
            assert (shares[0]>.5)!=(shares[1]>.5)
            assert (shares[1]>.5)==edge["entering"]

    leaders = read("leaders-13")
    assert leaders["count"]==sum(81-r["crossings"] for r in opposite)
    assert leaders["nominal_transitions"]==[[3,0,0],[214,0,64],[0,0,0]]
    assert leaders["disjoint"]==278
    for key,limit in [("limiting","first_overlap"),("weakest_change","first_positive"),("strongest","last_overlap")]:
        row = leaders[key]
        a = forces(row,"SSS",row["ratios"])
        b = forces(row,"WWW",row["ratios"])
        assert a==pytest.approx(row["source"],abs=1e-9)
        assert b==pytest.approx(row["web"],abs=1e-9)
        threshold = min(max(max(a)-x,max(b)-y)/2 for x,y in zip(a,b))
        assert threshold==pytest.approx(leaders[limit],abs=1e-9)


def test_possible_roller_leaders_include_exact_ties():
    from scripts.check_peak_stiffness import leader_summary

    a = np.array([[[[.375,.3125,.3125],[.5,.25,.25]]]])
    b = a[..., [1,0,2]]
    def check(error):
        return leader_summary(a,b,[[0,0]],[0],[(1,1,1)]*2,error)
    assert check(.03125)["count"]==1
    assert check(.03125)["disjoint"]==0
    assert check(.03124)["disjoint"]==1


def test_peak_threshold_counts_strict_crossings_in_both_directions():
    from scripts.check_roller_swaps import compare_peaks

    a = np.array([[[.4,.3,.3],[.29,.42,.29]]])
    b = a[:,::-1]
    result = compare_peaks(a,b,[[0,0]],[0,1])
    assert result["thresholds"][-1]==dict(limit=.4,source_only_over=1,candidate_only_over=1)
    assert result["peak_roll_changes"]==2
    assert [r["delta"] for r in result["extrema"][-2:]]==pytest.approx([-.02,.02])


def test_peak_screen_matches_error_box_corners():
    from itertools import product
    from scripts.check_peak_stiffness import screen_summary

    # Dyadic limits make equality on the 40% boundary reproducible.
    eps = 1/1024
    peak = np.array([.4-2*eps,.4-eps,.4,.4+eps,.4+2*eps])
    a = np.broadcast_to([.3,.38,.32],(1,1,5,3))
    b = np.stack((peak,.7-peak,np.full(5,.3)),axis=-1)[None,None]
    result = screen_summary(a,b,[[0,0]],[0],[(1,1,1)]*5,eps)
    corners = np.array(list(product((-eps,eps),repeat=3)))
    passes = (b[0,0,:,None,:]+corners).max(axis=-1)<=.4
    assert result["guaranteed"]==dict(count=int(passes.all(axis=1).sum()),disjoint=2)
    assert result["possible"]==dict(count=int(passes.any(axis=1).sum()),disjoint=4)
    assert result["guaranteed_crossings"]==1


def test_normalized_peak_interior_gain_can_reverse_corner_decision():
    import json
    from itertools import product
    from pathlib import Path
    from scipy.optimize import linprog
    from scripts.check_peak_stiffness import normalized_bounds

    data = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    record = json.loads((data/"workcell-web-400-gain-13.json").read_text())
    row = record["corner_check"]
    v,e = np.array(row["web"]),row["error"]
    low,high = normalized_bounds(v,e)
    corners = np.array(list(product((1-e,1+e),repeat=3)))*v
    peaks = corners.max(axis=1)/corners.sum(axis=1)
    assert low<.4<peaks.min()
    assert high==pytest.approx(peaks.max())
    assert peaks.min()==pytest.approx(row["corner_minimum"])
    assert np.all(abs(np.array(row["gains"])-1)<=e+1e-12)
    trial = v*row["gains"]
    assert trial.max()/trial.sum()==pytest.approx(low)
    # Independent feasibility test on unnormalized channels.
    for target,possible in [(low-1e-5,False),(low+1e-5,True)]:
        result = linprog(np.zeros(3),A_ub=np.eye(3)-target,b_ub=np.zeros(3),
                         bounds=list(zip(v*(1-e),v*(1+e))))
        assert result.success==possible
    assert all(r["always_within"]+r["always_above"]+r["uncertain"]==6561 for r in record["rows"])


def test_fixed_calibration_counts_match_direct_full_grid():
    from itertools import product
    from scripts.check_peak_stiffness import fixed_gain_summary

    web = np.array([[.4002,.3,.2998],[.29,.311,.399],[.39,.31,.30],[.42,.31,.27]])
    source = np.full_like(web,1/3)
    report = fixed_gain_summary(source,web)
    gains = np.array(list(product(np.arange(9950,10051,5),repeat=3)))/10000
    readings = gains[:,None,:]*web
    over = readings.max(axis=-1)/readings.sum(axis=-1)>.4
    totals = over.sum(axis=1)
    assert report["minimum"]["over"]==totals.min()
    assert report["maximum"]["over"]==totals.max()
    assert report["most_changes"]["changed"]==(over!=(web.max(axis=1)>.4)).sum(axis=1).max()
    assert report["calibrations"]==len(gains)==9261


def test_turn_schedule_wraps_independent_angle_errors():
    import json
    from pathlib import Path
    from scripts.check_platen_turn import schedules

    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/workcell-web-400-platen-schedule-13.json"
    record = json.loads(path.read_text())
    run = record["web"]
    assert record["source"]["majority_count"]==0
    assert len(run["transitions"])==2
    exit_edge,entry = run["transitions"]
    angles = (record["origin_deg"]+record["step_deg"]*np.arange(record["count"]))%360
    high = (angles>entry["bracket_deg"][1])&(angles<exit_edge["bracket_deg"][0])
    assert high.sum()==run["majority_count"]==51
    robust = [all(high[(i+j)%len(high)] for j in range(-2,3)) for i in range(len(high))]
    for row in run["schedules"]:
        stride = row["starts"]
        assert row["misses"]==sum(not any(high[i::stride]) for i in range(stride))
        assert row["possible_misses"]==sum(not any(robust[i::stride]) for i in range(stride))
    # A five-tick majority across the circular boundary has one protected tick.
    shares = np.full(7200,.5)
    shares[[-2,-1,0,1,2]] = .51
    trial = schedules(shares,.05)[0]
    assert trial["misses"]==5 and trial["possible_misses"]==9


def test_confirmation_under_angle_and_gain_errors_wraps_over_turn():
    from scripts.check_platen_turn import confirmation_counts

    # Two consecutive protected observations across the zero-angle boundary.
    loads = np.tile([.3,.3,.4],(7200,1))
    for center in (-10,0):
        loads[np.arange(center-2,center+3)] = [.25,.248,.502]
    rows = confirmation_counts(loads,.05)
    assert rows[0]["counts"][0]["misses"]==[9,9,10]
    assert rows[1]["counts"][0]["misses"]==[10,10,10]
    # A single common gain triple realizes the adverse normalized share.
    for row in rows:
        e = row["gain_error"]
        readings = loads*[1+e,1+e,1-e]
        shares = readings[:,2]/readings.sum(axis=1)
        assert row["protected_ticks"]==sum(all(shares[(i+j)%len(loads)]>.5 for j in range(-2,3))
                                            for i in range(len(loads)))


def test_angular_average_preserves_load_and_wraps_across_zero():
    import json
    from pathlib import Path
    from scripts.check_platen_turn import angular_average

    loads = np.random.default_rng(400).dirichlet([1,2,3],size=120)
    for ticks in (0,1,10,50):
        avg = angular_average(loads,ticks)
        assert avg.sum(axis=1)==pytest.approx(np.ones(len(loads)))
        assert avg.mean(axis=0)==pytest.approx(loads.mean(axis=0))
        if ticks:
            window = loads[np.arange(-ticks,ticks+1)]
            assert avg[0]==pytest.approx(((window[1:]+window[:-1])/2).mean(axis=0))
    folder = Path(__file__).resolve().parents[1]/"docs/physical_ai"
    result = json.loads((folder/"workcell-web-400-platen-averaging-13.json").read_text())
    baseline = json.loads((folder/"workcell-web-400-platen-confirmation-13.json").read_text())
    for key in ("source","web"):
        rows = result[key]["averaging"]
        assert rows[0]["peak"]==pytest.approx(baseline[key]["peak_loads"][2])
        assert rows[0]["misses_at_half_degree"]==baseline[key]["confirmation"][-1]["counts"][0]["misses"]
        assert all(r["protected_ticks"]<=r["majority_ticks"] for r in rows)


def test_periodic_response_preserves_force_and_obeys_recurrence_across_seam():
    from scripts.check_platen_turn import periodic_response

    loads = np.random.default_rng(400).dirichlet([1,2,3],size=17)
    for decay in (0.,.5,.999):
        for trace in (loads,loads[::-1]):
            result = periodic_response(trace,decay)
            assert result.sum(axis=1)==pytest.approx(np.ones(len(trace)))
            assert result.mean(axis=0)==pytest.approx(trace.mean(axis=0))
            assert result==pytest.approx(decay*np.roll(result,1,axis=0)+(1-decay)*trace)
    with pytest.raises(ValueError):
        periodic_response(loads,1.)
