"""The correct joint frame alone cannot certify a moving cover."""
from pathlib import Path

import numpy as np
import trimesh

from scripts.check_hinge_motion import check

REFERENCE = Path(__file__).resolve().parents[1] / "docs/physical_ai/offset-hinge-413-source.glb"


def test_detached_cover_keeps_rest_pose_but_fails_attachment(tmp_path):
    scene = trimesh.load_scene(REFERENCE, process=False)
    detached = trimesh.Scene()
    hinge, _ = scene.graph["hinge"]
    detached.graph.update(frame_from=detached.graph.base_frame, frame_to="hinge", matrix=hinge)
    for node in ("base", "cover"):
        transform, mesh = scene.graph[node]
        detached.add_geometry(scene.geometry[mesh], node_name=node, geom_name=node, transform=transform)
    path = tmp_path / "detached.glb"
    path.write_bytes(detached.export(file_type="glb"))
    returned = trimesh.load_scene(path, process=False)
    for node in ("base", "cover"):
        original, _ = scene.graph[node]
        current, _ = returned.graph[node]
        np.testing.assert_allclose(current, original)
    assert check(REFERENCE, REFERENCE, .01, check_cover=True)["passes"]
    assert check(REFERENCE, path, .01)["passes"]
    result = check(REFERENCE, path, .01, check_cover=True)
    assert not result["passes"]
    assert result["reason"] == "Hinge carries no mesh vertices"


def test_rotating_base_passes_cover_check_but_fails_fixed_base(tmp_path):
    scene = trimesh.load_scene(REFERENCE, process=False)
    coupled = trimesh.Scene()
    hinge, _ = scene.graph["hinge"]
    coupled.graph.update(frame_from=coupled.graph.base_frame, frame_to="hinge", matrix=hinge)
    for node in ("base", "cover"):
        transform, mesh = scene.graph[node]
        coupled.add_geometry(scene.geometry[mesh], node_name=node, geom_name=node, parent_node_name="hinge",
                             transform=np.linalg.solve(hinge, transform))
    path = tmp_path / "coupled.glb"
    path.write_bytes(coupled.export(file_type="glb"))
    assert check(REFERENCE, REFERENCE, .01, check_base=True)["passes"]
    assert check(REFERENCE, path, .01, check_cover=True)["passes"]
    combined = check(REFERENCE, path, .01, check_cover=True, check_base=True)
    assert not combined["passes"]
    errors = combined["fixed_base_corner_error_mm"]
    assert errors["0"] < .00001
    assert 283 < errors["90"] < 284


def test_height_gate_can_pass_the_wrong_bushing():
    from scripts.check_hinge_scan import classify, track

    centers = track(REFERENCE, np.linspace(0, np.pi/2, 361))
    np.testing.assert_allclose(centers, np.tile([.345,-.620],(361,1)), atol=1e-8, rtol=0)
    heights = np.full((4,9),.787)
    owners = np.full((4,9),"bushing-1-4")
    owners[1,:] = "bushing-1-1"
    owners[2,0] = "rail-1"
    heights[3,0] = .786
    assert classify(heights, owners) == dict(all_target=2,accepted=3,false_accepts=2,
                                            rejected_target=1,wrong_parts=["bushing-1-1","rail-1"])


def test_archived_hinge_scan_has_identical_neighbor_stops_on_both_cells():
    import json

    report = json.loads(REFERENCE.with_name("hinge-web-413-scan.json").read_text())
    for row in report["samples"]:
        assert row["missed_rays"] == 0
        if row["hinge"]=="right-hinge.glb":
            assert row["accepted"]==row["all_target"]==361
        else:
            assert row["neighbor_stops_deg"]==[i/4 for i in (*range(64,70),*range(97,103))]
            assert row["false_accepts"]==12
            assert row["accepted"]-12==row["all_target"]-row["rejected_target"]==10


def test_pivot_displacement_matches_rebased_glb_at_intermediate_angles(tmp_path):
    from scripts.check_hinge_scan import track
    from scripts.prepare_hinge_datum import build

    angles = np.deg2rad([0, 16.25, 45, 88.25, 90])
    original = track(REFERENCE, angles)
    for dx in (-.005,.02):
        path = tmp_path/f"shift{dx}.glb"
        path.write_bytes(build(.2+dx))
        offset = dx*np.column_stack((1-np.cos(angles),-np.sin(angles)))
        np.testing.assert_allclose(track(path, angles),original+offset,atol=1e-8,rtol=0)


def test_restored_hinge_scan_passes_both_cells_but_shifted_datum_loses_readings():
    import json

    report = json.loads(REFERENCE.with_name("hinge-web-413-recovery-scan.json").read_text())
    assert len(report["samples"])==14
    for row in report["samples"]:
        assert row["false_accepts"]==0
        if row["hinge"]=="CAD +0 mm":
            assert row["all_target"]==row["accepted"]==361
        else:
            assert row["accepted"]<361


def test_alignment_scan_keeps_first_failure_even_if_larger_offset_recovers():
    import json
    from scripts.check_hinge_scan import alignment_limits

    report = json.loads(REFERENCE.with_name("hinge-web-413-alignment.json").read_text())
    rows = report["samples"]
    assert len(rows)==202
    limits = alignment_limits(rows[::-1])
    assert limits==report["limits"]
    assert [r["last_initial_pass_mm"] for r in limits]==[-3.9,2.2,-3.6,1.8]
    assert all(r["first_failure"]["target_hits"]==9 for r in limits)
    cells = [{r["offset_mm"] for r in rows if r["cell"]==cell and not r["failed_stops"]}
             for cell in ("workcell.glb","decoded.glb")]
    assert cells[0]-cells[1]=={-3.7,1.9,2.,2.1,2.2}
    assert cells[1]-cells[0]=={-4.,-4.1}


def test_depth_margins_match_opposing_per_ray_errors():
    import json
    from scripts.check_hinge_scan import depth_margins

    # Maximize the source error and minimize the export error independently.
    source = np.array([[-.45,.2],[.4,-.4],[.3,-.48]])
    exported = np.array([[.7,-.2],[-.55,.1],[.1,.51]])
    for row in depth_margins(source,exported)["counts"]:
        bound = row["bound_mm"]
        passed = (np.abs(source)+bound<=.5).all(axis=1)
        failed = (np.maximum(np.abs(exported)-bound,0)>.5).any(axis=1)
        assert row["protected_stops"]==int((passed & failed).sum())

    report = json.loads(REFERENCE.with_name("hinge-web-413-depth.json").read_text())
    assert report["counts"][0]["protected_stops"]==82
    assert report["best_angle_deg"]==90
    assert report["source_slack_mm"]>.24
    assert .054<report["export_excess_mm"]<.055


def test_registration_center_requires_all_441_translations_and_excludes_edges():
    from scripts.check_hinge_scan import registration_counts

    shifts = np.array([(x,z) for x in range(-75,76,5) for z in range(-75,76,5)])
    source = np.zeros((len(shifts),9))
    exported = source.copy()
    square = (np.abs(shifts-[5,15])<=50).all(axis=1)
    exported[square,0] = .54
    rows = registration_counts(source,exported,shifts)
    assert rows[1]["protected"]==441
    assert rows[1]["nearest_center_for_50um_square_um"]==[5,15]
    assert rows[2]["nearest_center_for_50um_square_um"] is None
    exported[(shifts==[55,65]).all(axis=1),0] = 0.
    assert registration_counts(source,exported,shifts)[1]["nearest_center_for_50um_square_um"] is None


def test_independent_translations_and_missing_rays_match_exhaustive_subsets():
    from itertools import combinations
    from scripts.check_hinge_scan import independent_counts

    source = np.array([[.1,.2,.3],[-.49,.2,.1]])
    export = np.array([[.6,.1,.2],[-.6,.7,.2],[.6,.7,.8]])
    result = independent_counts(source,export)
    for loss,count in enumerate(result["protected_pairs_by_missing_rays"]):
        subsets = list(combinations(range(3),3-loss))
        expected = sum(all(np.abs(s[list(k)]).max()+.025<=.5 for k in subsets)
                       and all(np.abs(e[list(k)]).max()-.025>.5 for k in subsets)
                       for s in source for e in export)
        assert count==expected


def test_focused_layout_keeps_nine_rays_and_three_independent_witnesses():
    import json
    from scripts.check_hinge_scan import inspection_layouts

    layouts = inspection_layouts()
    regular,focused = layouts["regular"],layouts["focused"]
    assert len(np.unique(focused,axis=0))==9
    assert np.count_nonzero((regular!=focused).any(axis=1))==2
    assert np.all(np.abs(focused)<=1000)
    report = json.loads(REFERENCE.with_name("hinge-web-413-layout.json").read_text())
    for row in report["rows"]:
        assert row["offsets_um"]==layouts[row["layout"]].tolist()
        assert row["maximum_source_error_mm"]+report["depth_bound_mm"]<=.5
        count = sum(v-report["depth_bound_mm"]>.5 for v in row["minimum_export_error_mm_by_ray"])
        assert count==(3 if row["layout"]=="focused" else 1)
        for grid in (row,row["midpoint_counts"]):
            assert grid["protected_pairs_by_missing_rays"]==[grid["pairs"] if count>loss else 0 for loss in range(3)]


def test_closed_square_mask_matches_explicit_placement():
    from scripts.check_hinge_scan import inspection_layouts, mask_widths

    offsets = inspection_layouts()["focused"]
    source = np.zeros((3,9))
    export = source.copy()
    export[0,[3,5,7]] = .6
    export[1,[0,1]] = -.6
    export[2,8] = .51
    result = mask_widths(source,export,offsets)
    for width,count in result["protected_shifts"].items():
        masks = [((offsets>=[x,z]) & (offsets<=[x+int(width),z+int(width)])).all(axis=1)
                 for x in offsets[:,0] for z in offsets[:,1]]
        assert count==sum(all((np.abs(row[~mask])>.525).any() for mask in masks) for row in export)
    assert result["protected_shifts"]["100"]==2
    assert result["protected_shifts"]["150"]==1


def test_rotated_mask_bound_requires_attainable_diagonal():
    import pytest
    from scripts.check_hinge_scan import diagonal_square

    assert diagonal_square(np.array([[0,0]]))==0
    assert diagonal_square(np.array([[0,0],[3,4],[2,2]]))==pytest.approx(5/np.sqrt(2))
    with pytest.raises(ValueError,match="not certified"):
        diagonal_square(np.array([[0,0],[10,0],[5,8]]))


def test_square_spot_integrates_adjacent_cells_without_border_padding():
    from scripts.check_hinge_scan import spot_average
    field = np.random.default_rng(413).normal(size=(11,12,9))
    cells = (field[1:,1:]+field[1:,:-1]+field[:-1,1:]+field[:-1,:-1])/4
    np.testing.assert_array_equal(spot_average(field,0),field)
    for radius in (1,2,4):
        w = radius*2
        expected = np.array([[cells[i:i+w,j:j+w].mean(axis=(0,1)) for j in range(12-w)]
                             for i in range(11-w)])
        np.testing.assert_allclose(spot_average(field,radius),expected,atol=1e-14)


def test_partial_footprint_integrates_exposed_half_and_discards_smaller_patches():
    from scripts.check_hinge_scan import clipped_spots

    offsets = np.array([[850,25],[1300,0],[0,0]])
    x = np.arange(-130,131,2.5)
    field = np.broadcast_to(x[:,None,None],(105,105,3))
    for stride in (1,2):
        result,visible = clipped_spots(field,offsets,stride,450)
        assert visible==[.5,.5,1.]
        # A linear depth ramp averages to the center of each visible rectangle.
        expected = np.repeat(np.arange(-50,51,5),21)[:,None]+[-20,20,0]
        np.testing.assert_allclose(result,expected)
        small,visible = clipped_spots(field,offsets,stride,470)
        assert visible==[.375,.375,1.]
        np.testing.assert_allclose(small,expected[:,2:])


def test_flat_reference_keeps_original_indices_after_missing_and_partial_returns():
    from scripts.check_hinge_scan import flat_reference
    visible = [0.,1.,.75,1.,1.]
    baseline = [0.,0.,0.,.12,.005]
    source = np.array([[.01,.32,.35,.01],[.02,.31,.38,.02]])
    export = np.array([[.3,.8,.8,-.28],[.3,.8,.8,.01]])
    result = flat_reference(source,export,visible,baseline)
    assert result["indices"]==[1,4]
    assert result["protected_pairs_by_missing_rays"]==[4,2,0]
    assert result["all_returns_passes_at_200um"]==0
    assert result["all_returns_passes_at_500um"]==2


def test_transferred_probe_uses_world_height_and_checks_occluders():
    import pytest
    from scripts.check_bushing_transfer import read_spots

    face = trimesh.creation.box(extents=[.01,.002,.01])
    face.apply_translation([.33,.786,-.62])
    center = np.array([.33,-.62])
    offsets = np.array([[-1000,-1000],[0,0]])
    sites = read_spots([("face",face)],"face",center,offsets,5)
    assert sites.shape==(441,2)
    np.testing.assert_allclose(sites,0,atol=1e-10)
    cover = face.copy().apply_translation([0,.01,0])
    with pytest.raises(ValueError,match="Unexpected first hit"):
        read_spots([("face",face),("cover",cover)],"face",center,offsets,5)


def test_transferred_inspection_matches_original_control_and_distinguishes_other_parts():
    import json
    report = json.loads(REFERENCE.with_name("workcell-web-400-flat-transfer.json").read_text())
    original = json.loads(REFERENCE.with_name("hinge-web-413-flat.json").read_text())
    case = next(r for r in original["rows"] if r["strip_width_um"]==450 and r["step_um"]==5)
    rows = {r["name"]:r for r in report["rows"]}
    assert len(rows)==36
    assert rows["bushing-1-4"]["protected_pairs"]==case["protected_pairs_by_missing_rays"]
    assert all(r["source_passes"]==441 for r in rows.values())
    assert [sum(r["min_outliers"]>k for r in rows.values()) for k in range(3)]==[11,6,4]


def test_quarter_turns_rotate_sites_and_allow_different_worst_shifts(monkeypatch):
    from scripts import check_bushing_transfer as scan

    positions = []
    def sample(scene,name,center,offsets,step):
        if scene=="source":
            positions.append((center.copy(),offsets.copy()))
            return np.zeros((4,4))
        index = len(positions)-1
        errors = np.full((4,4),.3)
        errors[index,index:] = .1
        return errors

    monkeypatch.setattr(scan,"read_spots",sample)
    offsets = np.array([[1,2],[3,4],[5,6],[7,8]])
    result = scan.quarter_turns(["source","export"],"part",np.zeros(2),offsets,5,.025,.2)
    assert result["minimum_outliers"]==[0,1,2,3] and result["total"]==6
    np.testing.assert_allclose(positions[1][0],[.001985,.017005])
    np.testing.assert_array_equal(positions[3][1][0],[2,-1])


def test_subset_search_respects_shared_registration_and_site_cost():
    from scripts.check_bushing_transfer import individual_plan, optimize, subset_minima

    # Neither ray alone is reliable. Together at least one survives each shift.
    paired = subset_minima(np.array([[1,0,0,0],[0,1,0,0]],dtype=bool))
    assert paired[1]==paired[2]==0 and paired[3]==1
    single = subset_minima(np.array([[1,0,0,0]],dtype=bool))
    blank = subset_minima(np.zeros((1,4),dtype=bool))
    table = [paired,single,blank,single]
    plan = individual_plan(table)
    assert plan==dict(readings=4,visits=3,required_outliers=3,masks=[3,1,0,1])
    rows = optimize([table])
    assert rows[3]["covered"]==[1,1,0]
    assert rows[4]["covered"]==[1,1,1] and rows[4]["preserves_all"]==1


def test_held_out_tray_cannot_choose_a_training_tie():
    from scripts.check_bushing_transfer import optimize,subset_minima
    blank = subset_minima(np.zeros((1,4),dtype=bool))
    first = subset_minima(np.array([[1,0,0,0]],dtype=bool))
    last = subset_minima(np.array([[0,0,0,1]],dtype=bool))
    training = [[blank]*4]
    left = optimize(training,[[first]*4])[3]
    right = optimize(training,[[last]*4])[3]
    assert left["sites_by_turn"]==right["sites_by_turn"]
    assert left["covered"]==right["covered"]==[0,0,0]
    assert left["held_out"]!=right["held_out"]
    assert left["min_two_loss"]==0 and left["max_two_loss"]==1


def test_mirrored_sites_share_registration_and_rotate_as_one(monkeypatch):
    from scripts import check_bushing_transfer as scan

    patterns = []
    def sample(scene,name,center,offsets,step,dense=False):
        if scene=="source":
            patterns.append(center+offsets*1e-6)
            return np.zeros((2,8))
        # One of two blocks always detects the discrepancy, but which one depends on registration.
        return np.repeat(np.array([[.3,0],[0,.3]]),4,axis=1)

    monkeypatch.setattr(scan,"read_spots",sample)
    offsets = np.array([[-1000,-1000],[-1000,0],[-1000,1000],[0,0]])
    result = scan.mirrored_visits(["source","export"],"part",np.zeros(2),offsets,5,.025,.2)
    assert result["minimum_outliers"]==[0]*4 and result["opposite_totals"]==[8,8]
    np.testing.assert_allclose(patterns[0][:4]*[1,-1],patterns[0][4:])
    np.testing.assert_allclose(patterns[1],patterns[0][:,::-1]*[-1,1])


def test_three_visit_plan_replaces_one_visit_without_double_counting():
    import pytest
    from scripts.check_three_visits import choose, scores

    parts = [dict(minimum_outliers=[1,0,0,0],paired=[2,0,0,0])]
    assert scores(parts,0,1)==[1,1,0]
    assert choose(parts)==(0,1)
    with pytest.raises(ValueError):
        scores(parts,0,0)
    import json
    rows = json.loads(REFERENCE.with_name("workcell-web-400-three-visits.json").read_text())
    assert len(rows["cases"])==12
    assert rows["held_out_total"]==[23,17,10]


def test_probe_order_consumes_one_loss_budget_and_counts_only_travel_before_stop():
    from scripts.check_probe_order import evaluate
    parts = [{"minimum_outliers":v} for v in ([1,0,2,0],[0,0,0,0],[3,0,0,0])]
    result = evaluate(parts,(0,2,3,1),2)
    assert result["stop_histogram"]==[1,1,0,1]
    assert result["visits"]==7 and result["quarter_turns"]==7
    assert evaluate(parts,(0,2,3,1),0)["visits"]==6


def test_probe_travel_tradeoff_includes_return_after_early_stop():
    import json
    from scripts.check_probe_order import evaluate, study

    parts = [{"minimum_outliers":[0,0,1,0]}]
    assert evaluate(parts,(2,0,1,3),0,home=True)["quarter_turns"]==4
    report = study(REFERENCE.parent,tradeoff=True)
    assert report==json.loads(REFERENCE.with_name("workcell-web-400-probe-tradeoff.json").read_text())
    zero,one,two = report["worst_cases"]
    assert [r["optimal_ratio"] for r in zero["free"]]==[["0","2/37"],["2/37",None]]
    assert [r["optimal_ratio"] for r in zero["home"]]==[["0","1/20"],["1/20",None]]
    assert [(r["visits"],r["quarter_turns"]) for r in one["free"]]==[(112,76)]
    assert two["free"][0]["angles_deg"]==[0,90,180,270]


def test_closed_order_fit_excludes_the_scored_tray():
    import json
    from fractions import Fraction
    from scripts.check_probe_order import study, transfer

    data = REFERENCE.parent
    report = study(data,held_out=True)
    assert report==json.loads((data/"workcell-web-400-held-out.json").read_text())
    assert [r["delta"] for r in report["worst_cases"]]==["1/10","-21/5","73/20","1/5","89/20","0"]
    rows = json.loads((data/"workcell-web-400-quarter-turns.json").read_text())["rows"]
    for row in rows:
        if row["name"].startswith("bushing-3-"):
            row["minimum_outliers"] = [1,0,0,0]
    fold = transfer(rows,0,Fraction(1,40))["folds"][3]
    assert fold["angles_deg"]==[180,270,0,90]
    assert fold["visits"]==27 and fold["baseline_cost"]=="9"


def test_blocked_direction_preserves_part_identity_under_shared_losses():
    import json
    from scripts.check_probe_order import study

    report = study(REFERENCE.parent,blocked=True)
    assert report==json.loads(REFERENCE.with_name("workcell-web-400-blocked.json").read_text())
    for row in report["worst_cases"]:
        assert len(row["choices"])==3
        for option in row["choices"]:
            assert option["repeat_deg"]!=row["blocked_deg"]
            assert set(option["still_missing"])<=set(row["lost"])
            if row["losses"]==0:
                assert option["still_missing"]==row["lost"] and not option["additional"]
    row = report["worst_cases"][9]
    assert (row["losses"],row["blocked_deg"],row["baseline"])==(2,90,13)
    first,second,_ = row["choices"]
    assert first["still_missing"]==["bushing-3-3","bushing-3-6"]
    assert first["retained"]==11 and len(first["additional"])==2
    assert second["retained"]==10 and len(second["additional"])==3


def test_recovery_passes_keep_original_ids_and_bound_shorter_schedules():
    import json
    from itertools import combinations_with_replacement
    from scripts.check_probe_order import study

    data = REFERENCE.parent
    report = study(data,recover=True)
    assert report==json.loads((data/"workcell-web-400-recovery-passes.json").read_text())
    rows = json.loads((data/"workcell-web-400-quarter-turns.json").read_text())["rows"]
    for case in report["worst_cases"]:
        loss = case["losses"]
        target = [r for r in rows if r["total"]>loss]
        angles = sorted({0,90,180,270}-{case["blocked_deg"]})
        def missing(plan):
            return sorted(r["name"] for r in target if
                          sum(r["minimum_outliers"][a//90] for a in plan)<=loss)
        assert set(case["visits_deg"])==set(angles)
        assert missing(case["visits_deg"])==case["unreachable"]==missing(angles*(loss+1))
        visits = case["minimum_visits"]
        assert visits==len(case["visits_deg"])
        if visits>3:
            best = max(len(target)-len(missing(angles+list(extra)))
                       for extra in combinations_with_replacement(angles,visits-4))
            assert best==case["best_shorter"]<case["recovered_total"]


def test_mixed_pass_recovery_replays_every_original_two_loss_id():
    import json
    from scripts.check_three_visits import study

    data = REFERENCE.parent
    report = study(data,recover=True)
    assert report==json.loads((data/"workcell-web-400-mixed-passes.json").read_text())
    rows = json.loads((data/"workcell-web-400-mirror.json").read_text())["rows"]
    targets = [r for r in rows if sum(r["minimum_outliers"])>=3]
    assert len(targets)==13
    assert [r["readings"] for r in report["cases"]]==[44,20,36,32]
    for case in report["cases"]:
        plan = case["schedule"]
        assert {r["angle_deg"] for r in plan}=={0,90,180,270}-{case["blocked_deg"]}
        assert case["best_cheaper"]<13==case["retained"]
        assert sum(4*r["four_site"]+8*r["eight_site"] for r in plan)==case["readings"]
        for part in targets:
            assert sum(r["four_site"]*part["minimum_outliers"][r["angle_deg"]//90]+
                       r["eight_site"]*part["paired"][r["angle_deg"]//90] for r in plan)>2


def test_probe_window_respects_rotated_spots_and_reproduces_controls():
    import json
    from scripts.check_three_visits import study
    from scripts.check_probe_order import study as four_only

    data = REFERENCE.parent
    report = study(data,field=True)
    assert report==json.loads((data/"workcell-web-400-probe-field.json").read_text())
    assert report["four_site_um"]==[1180,2180]
    assert report["eight_site_um"]==[1180,6150]
    landscape,portrait,large,small = report["cases"]
    assert landscape["paired_deg"]==[90,270] and portrait["paired_deg"]==[0,180]
    assert large["plans"]==study(data,recover=True)["cases"]
    baseline = four_only(data,recover=True)["worst_cases"][-4:]
    assert [(p["retained"],p["visits"]) for p in small["plans"]]==[
        (p["recovered_total"],p["minimum_visits"]) for p in baseline]
    for case in report["cases"]:
        for plan in case["plans"]:
            for stop in plan["schedule"]:
                assert not stop["eight_site"] or stop["angle_deg"] in case["paired_deg"]


def test_sensor_roll_requires_recentring_and_keeps_quarter_turn_coverage():
    import json
    import math
    from scripts.check_three_visits import study

    data = REFERENCE.parent
    report = study(data,roll=True)
    assert report==json.loads((data/"workcell-web-400-probe-roll.json").read_text())
    assert report["usable_deg"]==[45]
    assert report["minimum_fixed_center_side_um"]>4500
    assert report["best"]["center_um"]==[-1000,1985]
    # A 45 degree square is a diamond in the pattern frame.
    assert math.isclose(report["best"]["side_um"],(2985+90+90)*math.sqrt(2),abs_tol=1e-6)
    assert report["plans"]==study(data,recover=True)["cases"]
    for row in report["neighbors"]:
        assert row["side_um"]>4500


def test_fixed_sensor_alignment_matches_corner_projection_at_roll_limits():
    import json
    from itertools import product
    from scripts.check_three_visits import study, swept_side
    from scripts.check_bushing_transfer import mirrored_offsets

    data = REFERENCE.parent
    report = study(data,alignment=True)
    assert report==json.loads((data/"workcell-web-400-probe-alignment.json").read_text())
    control = json.loads((data/"workcell-web-400-mirror.json").read_text())
    points = mirrored_offsets(np.array(control["offsets_um"]))
    for row in report["cases"]:
        drift = row["extra_center_error_um"]
        corners = (points[:,None,:]-report["center_um"]+
                   (90+drift)*np.array(list(product((-1,1),repeat=2)))).reshape(-1,2)
        for key in ("last_fit_deg","first_miss_deg"):
            error = row[key]
            if error is None:
                continue
            angles = np.deg2rad(np.linspace(45-error,45+error,51))
            diameter = 2*np.abs(corners @ np.stack((np.cos(angles),np.sin(angles)))).max()
            np.testing.assert_allclose(diameter,swept_side(points,error,drift),atol=1e-8,rtol=0)
            assert (diameter<=4500)==(key=="last_fit_deg")
    assert report["cases"][0]["last_fit_deg"]==.326
    assert report["cases"][-1]["first_miss_deg"]==0


def test_sensor_window_masks_use_the_same_shift_as_the_depth_sample():
    import json
    from itertools import product
    from scripts.check_bushing_transfer import window_masks, mirrored_offsets

    data = REFERENCE.parent
    offsets = np.array(json.loads((data/"workcell-web-400-mirror.json").read_text())["offsets_um"])
    relative = mirrored_offsets(offsets)-[-1000,1985]
    corners = np.array(list(product((-40,40),repeat=2)))
    shifts = np.array(list(product(range(-50,51,5),repeat=2)))
    for turn in window_masks(offsets):
        assert turn[45].all()
        for angle in (44,46):
            theta = np.deg2rad(angle)
            points = shifts[:,None,None,:]+relative[None,:,None,:]+corners
            rotated = (points[...,0]+1j*points[...,1])*np.exp(-1j*theta)
            valid = (np.maximum(abs(rotated.real),abs(rotated.imag))<=2250).all(axis=2)
            np.testing.assert_array_equal(turn[angle],valid)
            assert valid.all(axis=1).sum()==381
        relative = relative[:,::-1]*[-1,1]
    cases = json.loads((data/"workcell-web-400-window.json").read_text())["cases"]
    assert all(p["retained"]==13 for p in cases[3]["plans"])
    assert cases[2]["plans"][2]["lost"]==[]
    assert cases[4]["plans"][2]["lost"]==["bushing-1-4"]


def test_refit_keeps_one_schedule_across_sampled_roll_errors():
    import json
    from scripts.check_bushing_transfer import refit_window

    rows = [dict(name="part",minimum_outliers=[3,0,0,0],
                 visible={44:[0,1,0,0],45:[0,1,1,0],46:[0,0,1,0]})]
    cases = refit_window(dict(rows=rows,sha256={},step_um=5))["cases"]
    assert cases[0]["plans"][0]["retained"]==1
    assert cases[1]["plans"][0]["lost"]==["part"]
    saved = json.loads(REFERENCE.with_name("workcell-web-400-refit.json").read_text())
    assert [p["readings"] for p in saved["cases"][1]["plans"]]==[60,24,36,36]
    assert all(p["retained"]==13 for p in saved["cases"][1]["plans"])
    assert saved["cases"][2]["plans"][0]["lost"]==["bushing-1-6"]


def test_resize_window_requires_one_surviving_spot_at_every_shift_and_roll():
    import json
    from scripts.check_bushing_transfer import resize_window

    # Each shift has a different reliable spot, and the blocked direction cannot help.
    row = dict(name="part",minimum_outliers=[3,0,0,0],bad=[np.eye(2,dtype=bool)]*4)
    widths = [{45:np.full((2,2),side),43:np.array([[side,1],[1,side+.2]])}
              for side in (1000,4550,4600,4700)]
    result = resize_window(dict(rows=[row],sha256={},step_um=5),widths)
    case = result["cases"][0]
    assert case["minimum_side_um"]==4551
    assert case["requirements"][0]["repeat_deg"]==90
    assert case["plans"][0]["retained"]==1
    saved = json.loads(REFERENCE.with_name("workcell-web-400-resize.json").read_text())
    assert [r["minimum_side_um"] for r in saved["cases"]]==[4516,4574]
    assert all(p["retained"]==13 for r in saved["cases"] for p in r["plans"])


def test_continuous_roll_width_bounds_intermediate_corner_projections():
    import json
    from scripts.check_bushing_transfer import window_masks

    data = REFERENCE.parent
    points = np.array(json.loads((data/"workcell-web-400-mirror.json").read_text())["offsets_um"])
    bounds = window_masks(points,continuous=True)
    sampled = window_masks(points,widths=True)
    for turn,control in zip(bounds,sampled):
        for radius in (2,5):
            for angle,width in control.items():
                if abs(angle-45)<=radius:
                    assert np.all(width<=turn[45+radius]+1e-9)
    # Move one test site to give a projection maximum strictly between integer rolls.
    points[3] = [0,1000]
    interior = window_masks(points,continuous=True)[0][47][220,3]
    np.testing.assert_allclose(interior,2*np.hypot(1040,1025))
    assert interior>max(v[220,3] for v in window_masks(points,widths=True)[0].values())
    report = json.loads((data/"workcell-web-400-continuous.json").read_text())
    for case in report["cases"]:
        assert case["sufficient_side_um"]==case["sampled_lower_bound_um"]
        assert all(p["retained"]==13 for p in case["plans"])


def test_dense_registration_contains_every_original_shift_and_changes_field_limit():
    import json
    import hashlib
    from scripts.check_bushing_transfer import window_masks

    data = REFERENCE.parent
    offsets = np.array(json.loads((data/"workcell-web-400-mirror.json").read_text())["offsets_um"])
    coarse = window_masks(offsets,continuous=True)
    dense = window_masks(offsets,continuous=True,pitch=2.5)
    for original,refined in zip(coarse,dense):
        for angle in original:
            subset = refined[angle].reshape(41,41,8)[::2,::2].reshape(441,8)
            np.testing.assert_array_equal(subset,original[angle])
    report = json.loads((data/"workcell-web-400-dense.json").read_text())
    prior = (data/"workcell-web-400-continuous.json").read_bytes()
    assert report["reference_sha256"]==hashlib.sha256(prior).hexdigest()
    assert len(report["baseline"])==13
    for case in report["cases"]:
        for plan in case["plans"]:
            blocked = plan["blocked_deg"]==0
            assert plan["lost"]==(["bushing-1-6"] if blocked else [])
            assert plan["restored_side_um"]==case["side_um"]+(3 if blocked else 0)


def test_recenter_keeps_dense_control_and_checks_all_blockages():
    import json
    from scripts.check_bushing_transfer import retained_ids

    data = REFERENCE.parent
    trial = json.loads((data/"workcell-web-400-recenter.json").read_text())
    control = json.loads((data/"workcell-web-400-dense.json").read_text())
    assert trial["baseline"]==control["baseline"] and trial["reference_sha256"]==control["reference_sha256"]
    assert trial["unshifted"]["lost"]==[
        dict(interval_deg=c["interval_deg"],blocked_deg=p["blocked_deg"],missing=p["lost"])
        for c in control["cases"] for p in c["plans"] if p["lost"]]
    passed = trial["passing_offsets_um"]
    assert len(passed)==42 and min(passed,key=lambda p:p[0]**2+p[1]**2)==[1,1]
    assert [0,0] not in passed and trial["nearest"]==dict(dx_um=1,dz_um=1,lost=[])
    plan = dict(schedule=[dict(angle_deg=0,four_site=0,eight_site=3)])
    rows = [dict(name="part",bad=[np.eye(2,dtype=bool)])]
    widths = [{47:np.array([[5,0],[0,6]])}]
    assert not retained_ids(rows,plan,widths,47,5)
    assert retained_ids(rows,plan,widths,47,6)=={"part"}


def test_center_margin_includes_all_four_independent_drift_corners():
    import json
    from itertools import product
    from scripts.check_bushing_transfer import window_masks

    data = REFERENCE.parent
    offsets = np.array(json.loads((data/"workcell-web-400-mirror.json").read_text())["offsets_um"])
    center = np.array([-995,1990])
    envelope = window_masks(offsets,continuous=True,center=center,drift=4)
    explicit = [window_masks(offsets,continuous=True,center=center+delta)
                for delta in product((-4,4),repeat=2)]
    for i,turn in enumerate(envelope):
        for angle,widths in turn.items():
            np.testing.assert_allclose(widths,np.maximum.reduce([c[i][angle] for c in explicit]))
    report = json.loads((data/"workcell-web-400-centering-margin.json").read_text())
    assert report["best"]==dict(dx_um=5,dz_um=5,margin_um=4)
    assert len(report["trials"])==42
    assert [p["missing"] for p in report["next_step_losses"]]==[["bushing-1-6"]]*2


def test_expanded_center_search_preserves_nearer_tie_and_checks_next_drift(monkeypatch):
    import json
    from scripts import check_bushing_transfer as scan

    data = REFERENCE.parent
    raw = (data/"workcell-web-400-continuous.json").read_bytes()
    prior = json.loads(raw)
    baseline = set(json.loads((data/"workcell-web-400-recenter.json").read_text())["baseline"])
    def mask(offsets,continuous,pitch,center,drift):
        x,z = center[0]+1000,center[1]-1985
        return drift<=min(15,25-abs(x-20)-abs(z))
    monkeypatch.setattr(scan,"window_masks",mask)
    monkeypatch.setattr(scan,"retained_ids",lambda rows,plan,widths,angle,width:baseline if widths else set())
    result = scan.centering_margin([],[],baseline,prior,raw,expand=True)
    assert result["tested"]==873
    assert result["improvements"][-1]==dict(dx_um=10,dz_um=0,margin_um=15)
    assert len(result["next_step_losses"])==8


def test_extended_search_refines_off_grid_center_and_verifies_failure(monkeypatch):
    import json
    from scripts import check_bushing_transfer as scan

    data = REFERENCE.parent
    raw = (data/"workcell-web-400-continuous.json").read_bytes()
    prior = json.loads(raw)
    baseline = set(json.loads((data/"workcell-web-400-recenter.json").read_text())["baseline"])
    def mask(offsets,continuous,pitch,center,drift):
        x,z = center[0]+1000,center[1]-1985
        return drift<=500-abs(x-1015)-abs(z+10)
    monkeypatch.setattr(scan,"window_masks",mask)
    monkeypatch.setattr(scan,"retained_ids",lambda rows,plan,widths,angle,width:baseline if widths else set())
    result = scan.centering_margin([],[],baseline,prior,raw,beyond=True)
    assert result["coarse_center_um"]==[1000,0]
    assert result["best"]==dict(dx_um=1015,dz_um=-10,margin_um=500)
    assert result["tested"]==873 and len(result["next_step_losses"])==8


def test_trim_keeps_original_targets_even_when_dense_four_site_minima_drop():
    import json
    from scripts.check_three_visits import recovery

    part = dict(name="target",minimum_outliers=[0]*4,paired=[0,1,0,0])
    r = recovery([part],0,clipped=True,target_ids={"target"})
    assert r["retained"]==1 and r["readings"]==32 and r["best_cheaper"]==0
    report = json.loads(REFERENCE.with_name("workcell-web-400-trim.json").read_text())
    for case in report["cases"]:
        assert [p["readings"] for p in case["plans"]]==[60,24,36,40]
        assert all(p["retained"]==13 and p["best_cheaper"]==12 for p in case["plans"])
        assert case["plans"][3]["previous_visits"]==9 and case["plans"][3]["visits"]==7


def test_whole_visit_loss_charges_the_largest_contribution_once():
    import json
    from scripts.check_bushing_transfer import lost_pass_plan

    part = dict(name="target",minimum_outliers=[0,1,0,0],paired=[0,3,0,0])
    plan = dict(blocked_deg=0,readings=16,schedule=[
        dict(angle_deg=a,four_site=int(a!=90),eight_site=int(a==90)) for a in (90,180,270)])
    r = lost_pass_plan([part],{"target"},plan)
    assert r["original_retained"]==0 and r["retained"]==1
    assert r["readings"]==24 and r["visits"]==4 and r["best_cheaper"]==0
    data = json.loads(REFERENCE.with_name("workcell-web-400-outage.json").read_text())
    for case in data["cases"]:
        assert [p["original_retained"] for p in case["plans"]]==[8,7,8,8]
        assert [p["readings"] for p in case["plans"]]==[80,40,52,56]
        assert all(p["retained"]==13 and p["best_cheaper"]==12 for p in case["plans"])


def test_flagged_visit_retry_uses_same_angle_and_covers_two_remaining_losses():
    import json
    from scripts.check_bushing_transfer import lost_pass_plan

    part = dict(name="a",minimum_outliers=[0,1,3,0],paired=[0,1,0,0])
    plan = dict(blocked_deg=0,readings=16,schedule=[
        dict(angle_deg=a,four_site=int(a!=90),eight_site=int(a==90)) for a in (90,180,270)])
    result = lost_pass_plan([part],{"a"},plan,retry=True)
    assert [a["retry_sites"] for a in result["actions"]]==[0,4,0]
    assert result["worst_attempted_readings"]==20
    report = json.loads(REFERENCE.with_name("workcell-web-400-retry.json").read_text())
    for case in report["cases"]:
        assert [p["worst_attempted_readings"] for p in case["plans"]]==[68,32,44,48]
        for p in case["plans"]:
            assert p["fixed_readings"]>p["worst_attempted_readings"]
            assert sum(a["occurrences"]*a["lost_sites"] for a in p["actions"])==p["normal_readings"]


def test_late_retry_charges_return_trip_and_preserves_angle_specific_cost():
    import json
    from scripts.check_probe_order import late_study

    data = REFERENCE.parent
    report = late_study(data)
    assert report==json.loads((data/"workcell-web-400-late.json").read_text())
    for case in report["cases"]:
        plans = case["plans"]
        assert [p["after_home"]["break_even"] for p in plans]==["3","3","4","2"]
        assert all(p["last_pose"]["worst_cost_at_four"]<p["fixed_cost_at_four"] for p in plans)
        # With 90 blocked, a 180 degree retry needs four extra quarter turns but only four readings.
        assert plans[1]["after_home"]["worst_cost_at_four"]==24+4+8*4
        assert plans[1]["last_pose"]["peak_turns"]==4


def test_wait_checkpoints_include_final_pose_and_match_single_check_control():
    import json
    from fractions import Fraction
    from scripts.check_probe_order import late_study

    data = REFERENCE.parent
    report = late_study(data,check=True)
    assert report==json.loads((data/"workcell-web-400-checkpoints.json").read_text())
    for case,prior in zip(report["cases"],late_study(data)["cases"],strict=True):
        for plan,old in zip(case["plans"],prior["plans"],strict=True):
            assert plan["choices"][0]["cost_before_wait"]==old["last_pose"]["worst_cost_at_four"]
            for n,row in enumerate(plan["choices"],1):
                assert len(row["check_deg"])==n and row["check_deg"][-1]==row["order_deg"][-1]
                assert row["cost_before_wait"]+n*Fraction(row["wait_budget_per_check"])==plan["fixed_cost"]
        assert [min(p["choices"],key=lambda c:c["cost_before_wait"]+len(c["check_deg"]))["check_deg"]
                for p in case["plans"]]==[[90,180,270],[180],[90,270],[180]]


def test_overlapping_report_at_pose_boundary():
    import json
    from scripts.check_probe_order import late_study,pipeline_cost

    order = (0,90,180)
    plan = dict(actions=[dict(angle_deg=a,occurrences=1,lost_sites=4,retry_sites=4) for a in order])
    # Twelve readings and four quarter-turns. A failed final pass waits, then repeats.
    assert [pipeline_cost(plan,order,t) for t in (0,8,9)] == [32,40,41]
    data = REFERENCE.parent
    report = late_study(data,overlap=True)
    assert report == json.loads((data/"workcell-web-400-overlap.json").read_text())
    assert report["cases"][0]["plans"] == report["cases"][1]["plans"]


def test_report_jitter_can_cost_more_than_the_maximum_delay():
    import json
    from scripts.check_probe_order import late_study

    data = REFERENCE.parent
    result = late_study(data,jitter=True)
    assert result == json.loads((data/"workcell-web-400-report-jitter.json").read_text())
    for case in result["cases"]:
        plan = next(p for p in case["plans"] if p["blocked_deg"]==90)
        row = next(r for r in plan["cases"] if r["max_delay"]==9)
        assert row["unbuffered_costs_on_held_route"] == [48]+[56]*8+[53]
        assert (row["immediate"],row["held"],plan["fixed"]) == (56,53,56)


def test_corrupt_visit_and_two_positive_exposures():
    import json
    from itertools import combinations,product
    from scripts.check_probe_order import protected_by_votes,study

    for values in product(range(5),repeat=4):
        hits = [i for i,n in enumerate(values) for _ in range(n)]
        for losses in range(3):
            # After individual deletions, one arbitrary exposure can still disappear.
            survives = all(len(set(hits[i] for i in range(len(hits)) if i not in lost))>=3
                           for lost in combinations(range(len(hits)),min(len(hits),losses)))
            assert protected_by_votes(values,losses)==survives
    data = REFERENCE.parent
    result = study(data,corrupt=True)
    assert result == json.loads((data/"workcell-web-400-corrupt.json").read_text())
    last = result["cases"][-1]
    assert (len(last["targets"]),last["visits"],last["best_shorter"]) == (13,11,12)


def test_confirmation_with_persistent_direction_fault():
    import json
    from itertools import permutations
    from scripts.check_three_visits import study

    data = REFERENCE.parent
    report = study(data,persistent=True)
    assert report == json.loads((data/"workcell-web-400-persistent-direction.json").read_text())
    rows = json.loads((data/"workcell-web-400-mirror.json").read_text())["rows"]
    for key,expected in (("four_site",1),("mixed",6)):
        plan = report[key]
        assert len(plan["protected"])==expected
        assert plan["best_cheaper"]==expected-1
        for row in rows:
            if sum(row["minimum_outliers"])<=2:
                continue
            hits = [n*row["minimum_outliers"][a]+m*row["paired"][a]
                    for a,(n,m) in enumerate(plan["counts"])]
            # Enumerate the faulty direction and the only allowed positive direction.
            guaranteed = all(sum(hits)-hits[a]-hits[b]>2 for a,b in permutations(range(4),2))
            assert guaranteed == (row["name"] in plan["protected"])


def test_intermediate_azimuth_reaches_all_persistent_fault_targets():
    import hashlib
    import json
    from itertools import permutations
    from scripts.check_bushing_transfer import DIAGONALS,diagonal_plan

    data = REFERENCE.parent
    raw = (data/"workcell-web-400-mirror.json").read_bytes()
    targets = {r["name"]:r["paired"] for r in json.loads(raw)["rows"] if sum(r["minimum_outliers"])>2}
    report = json.loads((data/"workcell-web-400-diagonal.json").read_text())
    fine = json.loads((data/"workcell-web-400-diagonal-fine.json").read_text())
    assert fine == dict(report,step_um=2.5)
    assert report["mirror_sha256"] == hashlib.sha256(raw).hexdigest()
    assert report["angles_deg"] == DIAGONALS
    assert {r["name"] for r in report["rows"]} == targets.keys()
    plan = diagonal_plan(report["rows"],targets)
    assert plan == report["plan"]
    assert plan["recoverable_by_angle"].count(13)==1
    best = plan["best"]
    assert best["angles_deg"] == [0,90,180,270,292.5] and best["readings"]==112
    for row in report["rows"]:
        values = targets[row["name"]]+[row["diagonal"][DIAGONALS.index(292.5)]]
        hits = [k*v for k,v in zip(best["counts"],values,strict=True)]
        assert all(sum(hits)-hits[a]-hits[b]>2 for a,b in permutations(range(5),2))


def test_fifth_field_widths_match_direct_corner_projection():
    import hashlib
    import json
    from scripts.check_fifth_field import field_widths

    points = np.array([[1234.,-678.],[0.,0.],[300.,2000.]])
    for roll,radius in ((45,0),(67.5,5)):
        widths = field_widths(points,roll,radius)
        angles = np.deg2rad(np.linspace(roll-radius,roll+radius,1001))
        axes = np.array([np.cos(angles),np.sin(angles)])
        for i,shift in ((0,-50),(220,0),(440,50)):
            corners = points[:,None,:]+shift+np.array([[-40,-40],[-40,40],[40,-40],[40,40]])
            direct = 2*np.maximum(abs(corners@axes),abs(corners@np.array([-axes[1],axes[0]]))).max(axis=(1,2))
            np.testing.assert_allclose(widths[i],direct,rtol=0,atol=.0001)
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-fifth-field.json").read_text())
    assert report["control_sha256"]==hashlib.sha256((data/"workcell-web-400-diagonal.json").read_bytes()).hexdigest()
    assert [c["minimum_visible"] for c in report["cases"]]==[5,8,6,4]
    assert all(c["confirmation_side_um"]<4500 and c["protected"]==13 for c in report["cases"])


def test_fifth_field_drift_bounds_and_common_shift_witnesses():
    import json
    from scripts.check_fifth_field import drift_bound,field_widths

    # At zero roll a single site at x=2000 uses 50 registration and 40 half-spot.
    hits = {"part":np.ones((441,1),dtype=bool)}
    bound = drift_bound(np.array([[2000.,0.]]),0,0,hits,{"part":1})
    assert (bound["last_confirmed_um"],bound["first_unconfirmed_um"])==(160,161)
    assert bound["witnesses"]["part"]["reliable"]==0
    points = np.array([[100.,-600.],[400.,900.]])
    expanded = field_widths(points,67.5,5,450)
    direct = np.maximum.reduce([field_widths(points-[x,z],67.5,5)
                                for x in (-450,450) for z in (-450,450)])
    np.testing.assert_allclose(expanded,direct)
    data = REFERENCE.parent
    result = json.loads((data/"workcell-web-400-fifth-drift.json").read_text())
    assert [c["last_confirmed_um"] for c in result["cases"]]==[204,557,512,450]
    for case in result["cases"]:
        assert set(case["witnesses"])==set(case["unconfirmed"])
        for w in case["witnesses"].values():
            assert max(map(abs,w["field_shift_um"]))==case["last_confirmed_um"]+1
            assert w["reliable"]<w["required"]


def test_all_fields_share_the_drift_budget():
    import json
    from scripts.check_fifth_field import schedule_bound

    # A single centered spot at 45 degrees needs 2 sqrt(2) times the
    # sum of 40 µm half-spot, 50 µm registration and the drift allowance.
    field = (np.zeros((1,2)),{"part":np.ones((441,1),dtype=bool)})
    result = schedule_bound([field]*5,[1]*5,45,0)
    assert result["last_confirmed_um"]==int(2250/np.sqrt(2)-90)
    assert result["side_for_200um_drift_um"]==int(np.ceil(2*np.sqrt(2)*290))
    assert result["corner_counterexamples"]["part"]==[0]*5
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-schedule-drift.json").read_text())
    assert [r["last_confirmed_um"] for r in report["cases"]]==[8,8,None,None]
    assert [r["side_for_200um_drift_um"] for r in report["cases"]]==[5042,5042,5186,5391]
    for row in report["cases"]:
        assert set(row["unconfirmed"])==set(row["corner_counterexamples"])
        for key in ("corner_counterexamples","smaller_side_counterexamples"):
            assert row[key] and all(sum(sorted(v)[:3])<=2 for v in row[key].values())


def test_split_centers_keep_one_fault_domain_per_direction():
    import hashlib
    import json
    from itertools import combinations
    from scripts.check_fifth_field import split_fields

    field = (np.zeros((1,2)),{"part":np.ones((441,1),dtype=bool)})
    empty = (field[0],{"part":np.zeros((441,1),dtype=bool)})
    angles = [0,90,180,270,292.5]
    # One outlier at every visit needs five distinct angles with one visit each.
    assert split_fields([field]*5,angles,0)["visits"]==5
    assert split_fields([field]*2+[empty]*3,angles,0)["status"]=="infeasible"
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-split.json").read_text())
    assert report["control_sha256"]==hashlib.sha256((data/"workcell-web-400-diagonal.json").read_bytes()).hexdigest()
    for case in report["cases"]:
        assert sum(map(sum,case["counts"]))==case["visits"]==16
        assert len(case["directional_totals"])==13
        for counts in case["directional_totals"].values():
            assert all(sum(group)>2 for group in combinations(counts,3))


def test_reposition_budget_counts_changes_within_each_direction():
    import json
    from scripts.check_fifth_field import split_fields

    # The first two directions support both targets. At the third, opposite
    # sites cannot share one field. The remaining directions see no outliers.
    names = ("left","right")
    both = {name:np.ones((441,1),dtype=bool) for name in names}
    common = (np.zeros((1,2)),both)
    empty = (np.zeros((1,2)),{k:~v for k,v in both.items()})
    opposite = (np.array([[0,-3000],[0,3000]]),
                {k:np.tile(np.eye(2,dtype=bool)[i],(441,1)) for i,k in enumerate(names)})
    fields = [common,common,opposite,empty,empty]
    angles = [0,90,180,270,292.5]
    assert split_fields(fields,angles,5,moves=0)["status"]=="infeasible"
    assert split_fields(fields,angles,5,moves=1)["visits"]==14
    report = json.loads(REFERENCE.with_name("workcell-web-400-moves.json").read_text())
    for pitch in (1000,250):
        cases = [r for r in report["cases"] if r["pitch_um"]==pitch]
        assert [r.get("visits") for r in cases]==[None,17,16,16]
        for row in cases[1:]:
            assert np.count_nonzero(row["counts"])-5==row["moves"]<=row["move_cap"]
            assert all(sum(sorted(v)[:3])>2 for v in row["directional_totals"].values())


def test_closed_field_travel_and_exposure_crossover():
    import json
    from scripts.check_field_travel import rest_time,study

    assert rest_time(0,100,1000)==0
    assert rest_time(10,100,1000)==.2
    assert np.isclose(rest_time(20,100,1000),.3)
    report = study(REFERENCE.parent)
    assert report==json.loads(REFERENCE.with_name("workcell-web-400-travel.json").read_text())
    for case in report["cases"]:
        for r in case["routes"]:
            assert sum(s["exposures"] for s in r["stops"])==r["visits"]
            centers = [16.005+0j]+[(16.005+1j*s["offset_um"]/1000)*np.exp(1j*np.deg2rad(s["angle_deg"]))
                                   for s in r["stops"]]+[16.005+0j]
            assert abs(sum(abs(np.diff(centers)))-r["distance_mm"])<1e-6
    routes = report["cases"][1]["routes"]
    for exposure,expected in ((50,17),(100,16)):
        best = min(routes,key=lambda r:r["travel_ms"]+exposure*r["visits"])
        assert best["visits"]==expected


def test_roll_overlap_can_favor_a_longer_closed_path():
    import json
    from scripts.check_field_travel import motion_time,study

    opts = dict(roll_speed_deg_s=90,roll_acceleration_deg_s2=360,settle_ms=10)
    # One center, three exposures, two 0.5 s rotations and one settling wait.
    args = ([(292.5,0,3)],[10,10],100,1000)
    assert np.isclose(motion_time(*args,**opts,concurrent=False),1.41)
    assert np.isclose(motion_time(*args,**opts,concurrent=True),1.01)
    assert motion_time([(0,0,2)],[0,0],100,1000,**opts,concurrent=True)==0
    data = REFERENCE.parent
    report = study(data,roll=True)
    assert report==json.loads((data/"workcell-web-400-roll-travel.json").read_text())
    serial,_,overlap,_ = report["cases"]
    for old,new in zip(serial["routes"],overlap["routes"],strict=True):
        assert old["distance_mm"]<new["distance_mm"]
        assert old["travel_ms"]>new["travel_ms"]
    assert serial["equal_exposure_ms"]<85<overlap["equal_exposure_ms"]


def test_swept_clearance_finds_interior_and_edge_peaks():
    import json
    from scripts.check_field_clearance import swept_peak

    # An isolated triangle at mid-travel misses both stops.
    tri = np.array([[[-.1,1.,0.],[0.,3.,.1],[.1,2.,-.1]]])
    a,b = (-3,0),(3,0)
    assert all(swept_peak(tri,p,p,1)==-np.inf for p in (a,b))
    assert swept_peak(tri,a,b,1)==3.
    # None of the original vertices is in the swept box. Height equals x.
    plane = np.array([[[-10.,-10.,-10.],[10.,10.,-10.],[0.,0.,10.]]])
    assert np.isclose(swept_peak(plane,a,b,1),4.)
    assert np.isclose(swept_peak(plane,b,a,1),4.)
    report = json.loads(REFERENCE.with_name("workcell-web-400-field-clearance.json").read_text())
    source,export = [report["results"][f] for f in ("workcell.glb","decoded.glb")]
    assert len(source)==len(export)==13
    for route in source[0]["gap_um"]:
        assert all(r["gap_um"][route]>249.99 for r in source)
        assert all(r["gap_um"][route]<0 for r in export)
        assert [r["name"] for r in export if r["stops_only_gap_um"][route]>0]==["bushing-1-5","bushing-3-8"]


def test_common_head_lift_and_spot_range():
    import hashlib
    import json
    from scripts.check_field_standoff import lift_budget

    data = REFERENCE.parent
    raw = (data/"workcell-web-400-field-clearance.json").read_bytes()
    report = json.loads((data/"workcell-web-400-standoff.json").read_text())
    assert report["clearance_sha256"]==hashlib.sha256(raw).hexdigest()
    for name,rows in json.loads(raw)["results"].items():
        result = report["results"][name]
        assert lift_budget(rows,100,50)["lift_um"]==result["lift_um"]
        gaps = [g for r in rows for g in r["gap_um"].values()]
        assert min(gaps)+report["common_lift_um"]-50>=100
        if name=="decoded.glb":
            assert min(gaps)+report["common_lift_um"]-51<100
            assert result["range_um"]==[177,1299]
        low,high = result["range_um"]
        assert low<=733-result["highest"]["height_um"]-75<low+1
        assert high-1<733-result["lowest"]["height_um"]+75<=high


def test_lateral_sweep_covers_diagonal_offset_and_all_trays():
    import json
    from scripts.check_field_clearance import swept_peak

    tri = np.array([[[5.1,1.,4.1],[5.15,2.,4.11],[5.11,3.,4.15]]])
    a,b = np.array([-1.,0.]),np.array([1.,0.])
    assert swept_peak(tri,a,b)==-np.inf
    assert swept_peak(tri,a,b,4.2)==swept_peak(tri,a+.2,b+.2)==3.
    report = json.loads(REFERENCE.with_name("workcell-web-400-lateral.json").read_text())
    assert report["common_lift_um"]==483
    for mesh in ("workcell.glb","decoded.glb"):
        def gaps(error):
            return {k:v for c in report["cases"] if c["mesh"]==mesh and c["lateral_um"]==error
                    for k,v in c["worst_gap_before_lift_um"].items()}
        base,expanded = gaps(0),gaps(200)
        assert len(base)==len(expanded)==36
        assert all(base[k]>=expanded[k] for k in base)
        assert min(expanded.values())+483-50>=100
    assert min(expanded.values())+482-50<100
    assert sum(base[k]>expanded[k] for k in base)==4


def test_tilt_bounds_cover_rotated_square_and_replay_vertex():
    import json
    from scipy.spatial.transform import Rotation
    from scripts.check_field_clearance import tilt_envelope

    report = json.loads(REFERENCE.with_name("workcell-web-400-tilt.json").read_text())
    w = report["witness"]
    v = np.array(w["vertex_xyz_mm"])
    delta = v[[0,2]]-w["center_xz_mm"]
    corners = np.array([[x,0,z] for x in (-4,4) for z in (-4,4)])
    for case in report["cases"]:
        angle = np.deg2rad(case["tilt_deg"])
        pad,drop = tilt_envelope(case["tilt_deg"])
        for az in np.linspace(0,2*np.pi,33):
            axis = np.array([np.cos(az),0,np.sin(az)])
            change = Rotation.from_rotvec(angle*axis).apply(corners)-corners
            assert abs(change[:,[0,2]]).max()*1000<=pad+1e-9
            assert abs(change[:,1]).max()*1000<=drop+1e-9
        axis = np.array([delta[1],0,-delta[0]])/np.linalg.norm(delta)
        rotation = Rotation.from_rotvec(angle*axis)
        normal = rotation.apply([0,1,0])
        dy = -normal[[0,2]]@delta/normal[1]
        assert abs(rotation.inv().apply([delta[0],dy,delta[1]])).max()<=4
        gap = 683+1000*(dy-v[1])
        assert abs(gap-case["witness_gap_at_483_um"])<1e-8
        assert gap<100 and case["witness_minimum_lift_um"]<=case["common_sufficient_lift_um"]
    assert report["cases"][-1]["witness_gap_at_483_um"]<0


def test_tilt_range_replays_extrema_and_field_masks():
    import json
    from itertools import product
    from scripts.check_tilt_range import range_bounds
    from scripts.check_fifth_field import field_widths

    report = json.loads(REFERENCE.with_name("workcell-web-400-tilt-range.json").read_text())
    assert report["stops"]==8
    for case in report["cases"]:
        for groups in case["results"].values():
            for group in groups.values():
                for label,sign in (("near",-1),("far",1)):
                    p = group[label]
                    xy = np.array(p["relative_um"])
                    radius = max(np.linalg.norm(xy+d) for d in product((-200,200),repeat=2))
                    expected = case["standoff_um"]-p["height_um"]+sign*(75+radius*np.tan(np.deg2rad(case["tilt_deg"])))
                    assert np.isclose(expected,p["distance_um"])
                    x,z = p["shift_um"]
                    widths = field_widths((xy-[x,z])[None,:],(p["angle_deg"]+45)%90,5,200)
                    assert widths[(x+50)//5*21+(z+50)//5,0]<=4500
    assert report["cases"][-1]["results"]["decoded.glb"]["original"]["range_um"]==[325,1562]
    low,high = range_bounds(10,np.array([300,400]),900,45,0,0)
    np.testing.assert_allclose([low,high],[390,1390])


def test_oblique_rays_against_level_plane_and_export_gates():
    import json
    from scipy.spatial.transform import Rotation
    from scripts.check_oblique_spots import measure

    plane = np.array([[[-5000.,-931.,-5000.],[5000.,-931.,-5000.],[0.,-931.,5000.]]])
    for angle in (-2,0,2):
        rot = Rotation.from_euler("x",angle,degrees=True).as_matrix()
        distance,y,shift = measure(plane,np.zeros((1,2)),rot,5)
        np.testing.assert_allclose(distance,931/np.cos(np.deg2rad(angle)))
        np.testing.assert_allclose(y,-931)
        assert (shift>0)==(angle!=0)
    report = json.loads(REFERENCE.with_name("workcell-web-400-oblique.json").read_text())
    assert [r["gate_changes"] for r in report["results"]["workcell.glb"]]==[0]*4
    export = report["results"]["decoded.glb"]
    assert [len(r["changes"]) for r in export]==[3,8,8,11]
    for row in export:
        assert row["sites"]==1332
        for p in row["changes"]:
            assert (abs(p["level_um"])>225)!=(abs(p["tilted_um"])>225)


def test_oblique_part_confirmation_groups_repeats_by_angle():
    import json
    from scripts.check_oblique_spots import confirm

    prior = json.loads(REFERENCE.with_name("workcell-web-400-roll-travel.json").read_text())
    routes = prior["cases"][0]["routes"]
    counts = {("part",s["angle_deg"],s["offset_um"]):int(s["angle_deg"] in (0,270,292.5))
              for r in routes for s in r["stops"]}
    assert all(r["confirmed"]==["part"] for r in confirm(routes,counts,{"part"}))
    counts["part",0,-750] = 0
    assert all(not r["confirmed"] for r in confirm(routes,counts,{"part"}))
    report = json.loads(REFERENCE.with_name("workcell-web-400-oblique-parts.json").read_text())
    for cases in report["results"]["workcell.glb"].values():
        assert all(not r["confirmed"] for r in cases)
    export = report["results"]["decoded.glb"]
    for pose,rows in export.items():
        for r in rows:
            assert set(report["target_ids"])<=set(r["confirmed"])
            assert set(r["changes"])==({"bushing-1-8"} if pose in ("x_minus","independent") else set())


def test_registration_square_and_nominal_oblique_replay():
    import json
    from scripts.check_oblique_spots import measure

    plane = np.array([[[-5000.,-931.,-5000.],[5000.,-931.,-5000.],[0.,-931.,5000.]]])
    local = np.zeros((1,2))
    for step in (5,2.5):
        _,heights,_ = measure(plane,local,np.eye(3),step,registration=True)
        assert heights.shape==(441,1)
        np.testing.assert_allclose(heights,-931.)
    report = json.loads(REFERENCE.with_name("workcell-web-400-oblique-registration.json").read_text())
    for case in report["results"]["decoded.glb"]:
        assert case["nominal"]==[True,False,False]
        assert (case["level"],case["tilted"],case["lost"],case["gained"])==(257,83,174,0)
        cells = {(int(x),z) for x,zs in case["mixed_z_by_x_um"].items() for z in zs}
        assert len(cells)==case["mixed"]==83
        def fits(x,z,r):
            return all((x+i,z+j) in cells for i in range(-r,r+1,5) for j in range(-r,r+1,5))
        square = case["mixed_square"]
        assert fits(*square["center_um"],square["radius_um"])
        assert not any(fits(x,z,square["radius_um"]+5) for x,z in cells)


def test_registration_transfer_requires_every_offset_in_the_frozen_square():
    import hashlib
    import json
    from scripts.check_oblique_spots import transfer_summary

    grid = np.array([(x,z) for x in (-5,0,5) for z in (-5,0,5)])
    masks = {"target":np.arange(9)!=8}
    row = transfer_summary(masks,{"target"},grid,[0,0],5)
    assert row["center"]==["target"] and row["entire_window"]==[]
    assert row["target_cells"]==8 and row["missed_targets"]==["target"]
    data = REFERENCE.parent
    raw = (data/"workcell-web-400-oblique-registration.json").read_bytes()
    report = json.loads((data/"workcell-web-400-oblique-transfer.json").read_text())
    assert report["calibration_sha256"]==hashlib.sha256(raw).hexdigest()
    assert report["square"]==json.loads(raw)["results"]["decoded.glb"][0]["mixed_square"]
    for r in report["results"]["workcell.glb"]:
        assert not r["center"] and not r["nominal"]
    for r in report["results"]["decoded.glb"]:
        assert r["target_cells"]==r["window_cells"]==25
        assert set(report["targets"])<=set(r["entire_window"])
        assert set(r["entire_window"])==set(r["nominal"])|{"bushing-1-8"}


def test_independent_stop_errors_are_stricter_than_a_shared_shift():
    import json
    from scripts.check_oblique_spots import confirm,stop_minima

    # Either shared offset keeps three positive directions. Independent
    # offsets can erase both complementary directions in one scan.
    values = [[3,3],[3,3],[3,0],[0,3],[0,0]]
    counts = {(90*i,0):[np.array(v)] for i,v in enumerate(values)}
    routes = [dict(visits=5,stops=[dict(angle_deg=a,offset_um=d,exposures=1) for a,d in counts])]
    for mask,expected in (([True,False],True),([False,True],True),([True,True],False)):
        minima = stop_minima(counts,np.array(mask),1)
        hits = {("part",a,d):v for (a,d),v in minima.items()}
        assert bool(confirm(routes,hits,{"part"})[0]["confirmed"])==expected
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-independent.json").read_text())
    frozen = json.loads((data/"workcell-web-400-oblique-transfer.json").read_text())
    for mesh,cases in report["results"].items():
        for case in cases:
            for prior,plan in zip(frozen["results"][mesh],case["plans"],strict=True):
                assert prior["visits"]==plan["visits"]
                assert prior["entire_window"]==plan["confirmed"]


def test_diagonal_axes_keep_tilt_amplitude_and_replay_frozen_window():
    import json
    from scripts.check_oblique_spots import pose_matrix,measure

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-oblique-axes.json").read_text())
    control = json.loads((data/"workcell-web-400-independent.json").read_text())
    for mesh,cases in report["results"].items():
        assert cases[0]==control["results"][mesh][-1]
        assert [len(c["poses"]) for c in cases]==[5,9,17]
        assert all(c["plans"]==cases[0]["plans"] for c in cases)
    axes = report["results"]["decoded.glb"][-1]["poses"][1:]
    normals = np.array([pose_matrix(a,d)[:,1] for a,d in axes])
    np.testing.assert_allclose(normals[:,1],np.cos(np.deg2rad(2)))
    assert len(np.unique(normals.round(8),axis=0))==16
    # A sloped plane makes both shift axes observable in the cropped replay.
    tri = np.array([[[-5000.,-930.,-5000.],[5000.,-900.,-5000.],[0.,-950.,5000.]]])
    rot = pose_matrix(22.5,2)
    full = measure(tri,np.zeros((1,2)),rot,5,registration=True)[1]
    crop = measure(tri,np.array([[25.,-40.]]),rot,5,registration=True,radius=10)[1]
    np.testing.assert_allclose(crop.ravel(),full.reshape(21,21)[13:18,:5].ravel(),atol=1e-10)


def test_intermediate_tilts_retain_endpoint_confirmations(monkeypatch):
    import json
    from scripts import check_oblique_spots as scan

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-magnitudes.json").read_text())
    prior = json.loads((data/"workcell-web-400-oblique-axes.json").read_text())
    for mesh,case in report["results"].items():
        assert len(set(map(tuple,case["poses"])))==33
        assert not case["reductions"]
        for new,old in zip(case["plans"],prior["results"][mesh][1]["plans"],strict=True):
            assert new["confirmed"]==old["confirmed"]
            assert sorted(k for k,v in new["outliers_after_two_directions"].items() if v>2)==new["confirmed"]

    # A loss confined to the middle tilt must survive the reduction.
    def counts(mesh,pattern,stops,standoff,step,source,name,poses,square):
        return {(0,0):[np.array([int(d!=1)]) for _,d in poses]}
    monkeypatch.setattr(scan,"registration_counts",counts)
    meshes = {f"bushing-{i}-{j}":None for i in range(4) for j in range(9)}
    result = scan.magnitude_study(meshes,None,[(0,0)],[],931,5,False,None,set())
    assert len(result["reductions"])==36
    assert all(r["before"]==1 and r["after"]==0 for r in result["reductions"])


def test_third_dropout_replay_groups_stops_before_discarding_directions():
    import json
    from scripts.check_three_dropouts import study

    data = REFERENCE.parent
    report = study(data)
    assert report==json.loads((data/"workcell-web-400-three-dropouts.json").read_text())
    control = json.loads((data/"workcell-web-400-magnitudes.json").read_text())["results"]["decoded.glb"]
    assert report["visits"]==22 and report["best_with_fewer_visits"]==16
    assert report["best_at_most_17"]==11
    for field,cap in (("counts",22),("capped_counts",17)):
        counts = report[field]
        assert sum(counts)==cap
        retained = {}
        for name in report["retained_after_two_directions"]:
            totals = {}
            for (angle,_),n,hits in zip(report["stops"],counts,control["minima"][name],strict=True):
                totals[angle] = totals.get(angle,0)+n*hits
            retained[name] = sum(sorted(totals.values())[:3])
        if cap==22:
            assert retained==report["retained_after_two_directions"]
            assert min(retained.values())==4
        else:
            assert sorted(k for k,v in retained.items() if v>3)==report["capped_confirmed"]


def test_dropout_recovery_adds_exposures_without_new_motion():
    import json
    from scripts.check_field_travel import dropout_study

    data = REFERENCE.parent
    report = dropout_study(data)
    assert report == json.loads((data/"workcell-web-400-dropout-travel.json").read_text())
    for concurrent in (False,True):
        original,reallocated,recovery = [r for r in report["cases"] if r["concurrent"]==concurrent]
        assert [len(r["confirmed"]) for r in (original,reallocated,recovery)]==[3,11,17]
        assert [(s["angle_deg"],s["offset_um"]) for s in original["stops"]]==[
            (s["angle_deg"],s["offset_um"]) for s in recovery["stops"]]
        assert original["travel_ms"]==recovery["travel_ms"]<reallocated["travel_ms"]
        assert np.isclose(recovery["total_ms"]-original["total_ms"],5*report["exposure_ms"])
        assert sum(s["exposures"] for s in recovery["stops"])==22


def test_dropout_return_leg_needs_continuous_clearance():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-dropout-clearance.json").read_text())
    travel = (data/"workcell-web-400-dropout-travel.json").read_bytes()
    assert report["route_sha256"]==hashlib.sha256(travel).hexdigest()
    assert report["sha256"]==json.loads((data/"workcell-web-400-quarter-turns.json").read_text())["sha256"]
    assert len(report["cases"])==24
    for row in report["cases"]:
        bounded = bool(row["vertical_loss_um"])
        decoded = row["mesh"]=="decoded.glb"
        assert row["lift_um"]==((681 if bounded else 433) if decoded else (98 if bounded else 0))
        assert row["lower_gap_at_681_um"]>=100
        if row["route"].endswith("recovery"):
            assert not row["changed_from_original"]
        missed = row["missed_nominal_height_crossings"]
        if not decoded:
            assert not missed
        elif not bounded:
            alternate = row["route"].endswith("reallocated")
            assert len(missed)==4+alternate
            if alternate:
                assert missed["bushing-2-8"]==dict(leg=7,gap_um=-171.762943,stop_gap_um=2.283938)


def test_continuous_return_clips_height_and_merges_overlaps():
    from scripts.check_return_contact import contact_intervals

    # The rising ramp reaches Y=1 at X=3. A square with half-width 1
    # first touches it at X=2 and clears its end after X=5.
    ramp = np.array([[2.,0,0],[4.,2,0],[4.,2,1]])
    triangles = np.array([ramp,ramp[::-1],ramp+[4,0,0],ramp+[0,-2,0]])
    a,b = np.array([0.,0]),np.array([10.,0])
    assert np.allclose(contact_intervals(triangles,a,b,half=1,height=1),[[.2,.5],[.6,.9]])
    assert np.allclose(contact_intervals(triangles,b,a,half=1,height=1),[[.1,.4],[.5,.8]])


def test_return_contact_matches_archived_peak_and_two_separate_intervals():
    import json

    report = json.loads(REFERENCE.with_name("workcell-web-400-return-contact.json").read_text())
    prior = json.loads(REFERENCE.with_name("workcell-web-400-dropout-clearance.json").read_text())
    assert all(report[key]==prior[key] for key in ("route_sha256","sha256"))
    assert report["results"]["workcell.glb"]["intervals_mm"]==[]
    decoded = report["results"]["decoded.glb"]
    (a,b),(c,d) = decoded["intervals_mm"]
    assert 0<a<b<c<d<report["length_mm"]
    assert np.isclose(b-a+d-c,decoded["contact_mm"])
    assert np.isclose(decoded["percent"],91.016797)
    assert decoded["min_gap_um"]==-171.762943


def test_local_lift_propagates_an_interior_peak_in_both_directions():
    from scripts.check_return_contact import lift_profile

    floor = [[-20.,0,-20],[40.,0,-20],[-20.,0,40]]
    peak = [[9.9,.4,0],[10.,.4,1],[10.1,.4,0]]
    triangles = np.array([floor,peak])
    profile = lift_profile(triangles,np.array([0.,0]),np.array([20.,0]),4,10)
    assert profile["lift_um"]==[200,250,250,250,200]
    assert profile["lower_gap_um"]==100


def test_return_lift_distance_average_and_slope():
    import json

    report = json.loads(REFERENCE.with_name("workcell-web-400-return-lift.json").read_text())
    control = json.loads(REFERENCE.with_name("workcell-web-400-return-contact.json").read_text())
    for key in ("route_sha256","sha256","target","length_mm"):
        assert report[key]==control[key]
    assert all(max(row["lift_um"])==0 for row in report["results"]["workcell.glb"])
    fixed,free,limited,fine = report["results"]["decoded.glb"]
    assert fixed["lift_um"]==[272,272]
    assert free["mean_um"]<fine["mean_um"]<limited["mean_um"]<fixed["mean_um"]
    for row in (fixed,free,limited,fine):
        assert row["lower_gap_um"]>=row["reserve_um"]==100
        v = np.array(row["lift_um"])
        assert np.isclose(row["mean_um"],np.mean((v[1:]+v[:-1])/2))
        if row["slope_limit_um_mm"]:
            assert max(abs(np.diff(v)))*row["segments"]/report["length_mm"]<=10+1e-10


def test_return_time_includes_both_transitions_and_axis_limits():
    from scripts.check_return_contact import transition_cost

    # A continuous 1 mm ascent over 10 mm. Vertical acceleration limits
    # the triangular move, while an intermediate collinear node adds no stop.
    profile = dict(segments=2,slope_limit_um_mm=None,lift_um=[0,500,1000])
    row = transition_cost(profile,10,[0,0],100,1000,10,25)
    assert row["straight_runs"]==1
    assert np.isclose(row["return_ms"],400)
    assert np.isclose(row["total_ms"],800)
    assert row["vertical_travel_um"]==2000


def test_return_profiles_share_endpoint_reserve_and_travel():
    import json
    from scripts.check_return_contact import transition_cost

    timing = json.loads(REFERENCE.with_name("workcell-web-400-return-timing.json").read_text())
    lift = json.loads(REFERENCE.with_name("workcell-web-400-return-lift.json").read_text())
    for key in ("route_sha256","sha256","target","length_mm"):
        assert timing[key]==lift[key]
    for mesh,row in timing["results"].items():
        endpoints = np.maximum(0,np.ceil(100-np.array(row["endpoint_gap_um"])))
        assert endpoints.tolist()==row["endpoint_lift_um"]
        for profile,cost in zip(lift["results"][mesh],row["costs"],strict=True):
            replay = transition_cost(profile,timing["length_mm"],endpoints,**row["limits_mm_s_and_mm_s2"])
            for k,v in replay.items():
                assert cost[k]==v or np.isclose(cost[k],v)
            assert cost["vertical_travel_um"]==(413 if mesh=="decoded.glb" else 0)
    fixed,free,coarse,fine = timing["results"]["decoded.glb"]["costs"]
    assert fixed["total_ms"]<coarse["total_ms"]<fine["total_ms"]<free["total_ms"]


def test_overlap_inverse_motion_and_clearance_for_interior_peak():
    from scripts.check_return_contact import overlap_cost, position, reach_time

    for distance in (0.,.25,1.,5.):
        for x in np.linspace(0,distance,41):
            t = reach_time(x,distance,10,100)
            assert np.isclose(position(t,distance,10,100),x)
    # Both endpoint intervals require full lift even though the endpoints clear.
    cost = overlap_cost(np.array([0.,200.,0.]),20,[0.,0.],100,1000,10,100)
    assert cost["lead_ms"]==cost["tail_ms"]==64
    assert cost["lower_gap_um"]==100
    assert np.isclose(cost["total_ms"],428)


def test_overlapping_return_matches_endpoint_and_motion_limits():
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-return-overlap.json").read_text())
    prior = json.loads((data/"workcell-web-400-return-timing.json").read_text())
    for key in ("sha256","route_sha256","length_mm","target"):
        assert report[key]==prior[key]
    for name,mesh in report["results"].items():
        control = prior["results"][name]
        for key in ("endpoint_lift_um","limits_mm_s_and_mm_s2"):
            assert mesh[key]==control[key]
        last = control["costs"][0]["total_ms"]
        for row in mesh["costs"]:
            assert row["lower_gap_um"]>=100
            assert row["planar_ms"]<=row["total_ms"]<=last
            last = row["total_ms"]
    fine = report["results"]["decoded.glb"]["costs"][-1]
    assert (fine["lead_ms"],fine["tail_ms"],fine["peak_um"])==(4,23,272)


def test_constant_phase_shift_bounds_and_padding():
    import json
    from scripts.check_return_contact import phase_study

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-return-phase.json").read_text())
    prior = json.loads((data/"workcell-web-400-return-overlap.json").read_text())
    for key in ("sha256","route_sha256","length_mm","target"):
        assert report[key]==prior[key]
    for name,mesh in report["results"].items():
        assert mesh["nominal"]==prior["results"][name]["costs"][-1]
        for case in mesh["cases"]:
            assert case["protected_lower_um"]>=100
            assert case["pad_each_ms"]==(case["error_ms"] if name=="decoded.glb" else 0)
            for sample in case["unprotected"]:
                assert sample["lower_um"]<=sample["sampled_um"]+1e-8
    cases = report["results"]["decoded.glb"]["cases"]
    early,late = cases[1]["unprotected"]
    assert early["shift_ms"]==-1 and 99.99<early["sampled_um"]<100<late["lower_um"]
    assert cases[-1]["unprotected"][0]["sampled_um"]<0
    # An empty path with no vertical motion cannot be sensitive to phase.
    flat = phase_study(np.array([200.,200.]),np.full(3,200.),10,[0.,0.],
                       dict(peak_um=0,lead_ms=0,tail_ms=0,total_ms=200),
                       dict(speed=100,acceleration=1000,z_speed=10,z_acceleration=100))
    assert all(c["protected_lower_um"]==200 and c["scheduled_ms"]==200 for c in flat["cases"])


def test_combined_phase_and_height_tradeoff():
    import json
    from scripts.check_return_contact import phase_study

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-return-tracking.json").read_text())
    prior = json.loads((data/"workcell-web-400-return-phase.json").read_text())
    for key in ("sha256","route_sha256","length_mm","target"):
        assert report[key]==prior[key]
    for name,mesh in report["results"].items():
        control = prior["results"][name]
        assert mesh["nominal"]==control["nominal"]
        assert mesh["combinations"]==36
        case, = [c for c in control["cases"] if c["error_ms"]==mesh["phase_error_ms"]]
        expected = min(s["lower_um"] for s in case["unprotected"])-mesh["vertical_loss_um"]
        assert np.isclose(mesh["frontier"][0]["lower_before_bias_um"],expected)
        for row in mesh["frontier"]:
            assert row["lower_um"]>=100
            if row["uniform_bias_um"]:
                assert row["lower_um"]-1<100
    rows = report["results"]["decoded.glb"]["frontier"]
    assert [(r["lead_pad_ms"],r["tail_pad_ms"],r["peak_um"]) for r in rows]==[
        (0,0,324),(0,2,323),(0,5,322)]
    flat = phase_study(np.full(2,112.5),np.full(3,112.5),10,np.zeros(2),
                       dict(peak_um=0,lead_ms=0,tail_ms=0,total_ms=200),
                       dict(speed=100,acceleration=1000,z_speed=10,z_acceleration=100),tracking=True)
    only, = flat["frontier"]
    assert only["uniform_bias_um"]==38 and only["lower_um"]==100.5


def test_final_approach_reverses_the_return_only_ranking():
    import json
    from scripts.check_field_travel import rest_time

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-return-handoff.json").read_text())
    prior = json.loads((data/"workcell-web-400-return-tracking.json").read_text())
    for key in ("sha256","route_sha256","length_mm","target"):
        assert report[key]==prior[key]
    for name,row in report["results"].items():
        assert row["approach_mm"]==1
        assert np.isclose(row["approach_ms"],2000*np.sqrt(.001))
        assert row["incoming_gap_um"]+row["entry_lift_um"]>=150
        for case,plan in zip(row["cases"],prior["results"][name]["frontier"],strict=True):
            first,last = plan["endpoint_lift_um"]
            moves = abs(first-row["entry_lift_um"]),abs(last-row["home_lift_um"])
            reset = sum(1000*rest_time(d/1000,10,100) for d in moves)
            expected = row["approach_ms"]+95+reset+plan["scheduled_ms"]+(10 if plan["peak_um"] else 0)
            assert np.isclose(expected,case["total_ms"])
            assert case["lower_um"]>=100
    a,b,c = report["results"]["decoded.glb"]["cases"]
    assert a["return_ms"]<b["return_ms"]<c["return_ms"]
    assert a["total_ms"]>b["total_ms"]>c["total_ms"]
    assert np.isclose(c["total_ms"]-report["results"]["workcell.glb"]["cases"][0]["total_ms"],42)


def test_handoff_range_rounds_outward_and_tracks_exposure_height():
    import hashlib
    import json
    from scripts.check_handoff_range import range_budget

    assert range_budget(np.array([-12.1,20.5]),250,75)==[154,338]
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-handoff-range.json").read_text())
    for name,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{name}.json").read_bytes()).hexdigest()==digest
    assert report["visible_pairs"]==5*report["registrations"]==125
    assert report["common_um"]==[174,489]
    decoded = report["results"]["decoded.glb"]
    assert decoded["max_step_difference_um"]<.002
    assert [c["required_um"] for c in decoded["cases"]]==[[261,489],[260,488],[259,487]]
    assert all(c["standoff_um"]==c["peak_um"]+64 for c in decoded["cases"])


def test_ray_extrema_ignore_unselected_shifts_and_sites():
    from scripts.check_handoff_range import ray_extrema

    field = np.zeros((37,37,2))
    field[0,0,0] = 100
    field[36,36,1] = -500
    field[20,20,1] = -3
    field[36,36,0] = 4
    visible = np.zeros((441,2),dtype=bool)
    visible[-1,0] = True
    visible[10*21+10,1] = True
    result = ray_extrema(field,5,visible)
    assert result==dict(min_um=-3,max_um=4,step_um=5,samples_per_spot=289)


def test_final_exposure_individual_ray_range_contains_spot_means():
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-handoff-rays.json").read_text())
    control = json.loads((data/"workcell-web-400-handoff-range.json").read_text())
    assert report["inputs"]==control["inputs"]
    assert report["common_um"]==[174,491]
    for name,result in report["results"].items():
        extrema = result["ray_extrema"]
        assert [row["samples_per_spot"] for row in extrema]==[289,1089,4225]
        assert all(row["min_um"]==extrema[0]["min_um"] and row["max_um"]==extrema[0]["max_um"]
                   for row in extrema)
        margin = 2 if name=="decoded.glb" else 0
        for case,prior in zip(result["cases"],control["results"][name]["cases"],strict=True):
            low,high = prior["required_um"]
            assert case["mean_required_um"]==[low,high]
            assert case["required_um"]==[low-margin,high+margin]


def test_continuous_spot_finds_interior_peak_and_rejects_ambiguous_coverage():
    import pytest
    from scripts.check_handoff_range import continuous_extrema

    corners = np.array([[-2,0,-2],[2,0,-2],[2,0,2],[-2,0,2]])
    peak = [.13,8,.27]
    fan = np.array([[corner,corners[(i+1)%4],peak] for i,corner in enumerate(corners)])
    center = np.zeros(2)
    assert continuous_extrema(fan,center,1)["max_um"]==8
    with pytest.raises(ValueError,match="Incomplete"):
        continuous_extrema(fan[:-1],center,1)
    with pytest.raises(ValueError,match="Overlapping"):
        continuous_extrema(fan[[0,1,2,0]],center,1)


def test_continuous_handoff_agrees_with_sampled_extremes():
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-handoff-continuous.json").read_text())
    prior = json.loads((data/"workcell-web-400-handoff-rays.json").read_text())
    assert report["inputs"]==prior["inputs"]
    assert report["common_um"]==prior["common_um"]==[174,491]
    for name,row in report["results"].items():
        sites = row["continuous_sites"]
        fine = prior["results"][name]["ray_extrema"][-1]
        assert len(sites)==5
        assert abs(min(s["min_um"] for s in sites)-fine["min_um"])<1e-6
        assert abs(max(s["max_um"] for s in sites)-fine["max_um"])<1e-6
        assert row["cases"]==prior["results"][name]["cases"]


def test_tilt_clearance_matches_an_infinite_plane_at_the_low_corner():
    from scripts.check_handoff_range import tilt_cases

    plane = np.array([[[-20000,0,-20000],[30000,0,-20000],[-20000,0,30000]]])
    for case in tilt_cases(plane,[np.zeros(2)],50,250,50,25):
        theta = np.deg2rad(case["tilt_deg"])
        expected = (200-4000*np.sqrt(2)*np.sin(theta))/np.cos(theta)
        assert np.isclose(case["min_normal_gap_um"],expected,atol=1e-8,rtol=0)
        assert case["below_reserve"]==0


def test_final_handoff_tilt_loses_reserve_without_contact():
    import json

    report = json.loads(REFERENCE.with_name("workcell-web-400-handoff-tilt.json").read_text())
    prior = json.loads(REFERENCE.with_name("workcell-web-400-handoff-continuous.json").read_text())
    assert report["inputs"]==prior["inputs"]
    assert report["level_common_um"]==prior["common_um"]
    assert report["tested_common_um"]==[154,505]
    for name,row in report["results"].items():
        level,*tilted = row["tilt_cases"]
        assert level["range_um"]==row["cases"][-1]["required_um"]
        assert level["min_normal_gap_um"]>=100
        assert all(c["poses"]==24 and c["min_normal_gap_um"]>0 for c in tilted)
        assert all(c["below_reserve"]==(4 if name=="decoded.glb" else 0) for c in tilted)


def test_whole_micrometre_correction_on_flat_surface():
    from scripts.check_handoff_range import tilt_cases

    plane = np.array([[[-20000,0,-20000],[30000,0,-20000],[-20000,0,30000]]])
    report = tilt_cases(plane,[np.zeros(2)],50,151,50,25,correct=True)
    for c in report["cases"]:
        angle = np.deg2rad(c["tilt_deg"])
        expected = max(0,np.ceil(100*np.cos(angle)+4000*np.sqrt(2)*np.sin(angle)-101))
        assert c["minimum_lift_um"]==expected
    assert report["fixed_lift_um"]==49


def test_handoff_correction_clears_all_poses_and_extends_sensor_range():
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-handoff-correction.json").read_text())
    prior = json.loads((data/"workcell-web-400-handoff-tilt.json").read_text())
    assert report["inputs"]==prior["inputs"]
    assert report["fixed_common_um"]==report["adaptive_common_um"]==[154,541]
    for name,result in report["results"].items():
        assert result["tilt_cases"]==prior["results"][name]["tilt_cases"]
        correction = result["correction"]
        expected = [0,3,7,18,36] if name=="decoded.glb" else [0]*5
        assert [c["minimum_lift_um"] for c in correction["cases"]]==expected
        assert correction["fixed_lift_um"]==max(expected)
        for case in correction["cases"]:
            if case["minimum_lift_um"]:
                assert case["previous_gap_um"]<100
            for key in ("fixed","adaptive"):
                assert case[key]["min_normal_gap_um"]>=100
                assert case[key]["below_reserve"]==0


def test_tilted_approach_catches_midstroke_peak_with_normal_motion():
    from scripts.check_tilted_approach import approach_gap

    # The patch clears the footprint at both ends. Its last point leaves
    # at travel fraction 3.1/4 as the surface rises one unit.
    patch = np.array([[[-2.,-5.,0.],[-2.1,-5.,.2],[-2.,-5.,-.2]]])
    delta = np.array([4.,1.,0.])
    assert np.isclose(approach_gap(patch,delta,1),5-3.1/4)
    assert np.isclose(approach_gap(patch+delta,-delta,1),5-3.1/4)


def test_tilted_approach_requires_more_lift_than_final_exposure():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-tilted-approach.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    assert report["results"]["workcell.glb"]["extra_lift_um"]==0
    decoded = report["results"]["decoded.glb"]
    assert sum(c["poses"] for c in decoded["cases"])==99
    assert sum(c["below_reserve"] for c in decoded["cases"])==1
    witness = decoded["cases"][-1]
    assert witness["min_gap_um"]<100<witness["final_gap_same_pose_um"]
    assert decoded["extra_lift_um"]==6
    assert max(decoded["min_gap_by_extra_um"][:-1])<100<=decoded["min_gap_by_extra_um"][-1]


def test_paired_exposures_isolate_the_extra_site_and_replay_clearance():
    import hashlib
    import json
    from scripts.check_bushing_transfer import mirrored_offsets
    from scripts.check_paired_exposures import exposure_sites

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-paired-exposures.json").read_text())
    def read(key):
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==report["inputs"][key]
        return json.loads(raw)
    approach = read("tilted-approach")
    pattern = (mirrored_offsets(np.array(read("diagonal")["offsets_um"]))+[17005,-1985])@np.array([[0,1],[-1,0]])
    square = read("magnitudes")["square"]
    assert report["common_um"]==[154,560]
    for mesh,row in report["results"].items():
        for view in row["views"]:
            ids,_ = exposure_sites(pattern,np.array(view["pivot_xz_um"]),square)
            assert ids==view["site_indices"]
            assert sum(c["poses"] for c in view["cases"])==99
            assert all(c["below_reserve"]==0 for c in view["cases"])
            assert view["min_gap_um"]>=approach["results"][mesh]["min_gap_by_extra_um"][-1]-1e-6
    previous,final = report["results"]["decoded.glb"]["views"]
    assert set(previous["site_indices"])-set(final["site_indices"])=={5}
    assert previous["shared_range_um"]==[314,538]
    assert previous["range_um"]==[314,560]
    assert final["range_um"]==[284,547]


def test_penultimate_site_omission_loses_two_robust_confirmations():
    import hashlib
    import json
    from scripts.check_site_omission import retained

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-site-omission.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    plan = json.loads((data/"workcell-web-400-three-dropouts.json").read_text())
    archive = json.loads((data/"workcell-web-400-magnitudes.json").read_text())
    assert report["threshold_um"]==225 and report["archive_standoff_um"]==931
    for name,r in report["results"].items():
        assert r["local_combinations"]==2475 and r["local_site_hits"]==0
        for row in r["rows"]:
            minima = archive["results"][name]["minima"][row["name"]].copy()
            for i,n in enumerate(row["stop_minima"]):
                minima[plan["stops"].index([90,250])] = n
                assert retained(minima,plan["stops"],plan["capped_counts"])==row["retained"][i]
    assert report["results"]["workcell.glb"]["confirmed"]==[[],[]]
    before,after = report["results"]["decoded.glb"]["confirmed"]
    assert before==plan["capped_confirmed"]
    assert set(before)-set(after)=={"bushing-2-6","bushing-3-4"}


def test_omission_recovery_preserves_target_identity_and_charges_motion():
    import json
    from scripts.check_site_recovery import study

    data = REFERENCE.parent
    report = study(data)
    assert report==json.loads((data/"workcell-web-400-site-recovery.json").read_text())
    assert report["best_at_most_17"]==10 and report["minimum_visits"]==18
    old,capped,full = report["cases"]
    assert old["missing"]==["bushing-2-6","bushing-3-4"]
    assert capped["missing"]==["bushing-2-1"] and not full["missing"]
    assert len(full["retained"])==11 and min(full["retained"].values())==4
    for case in (capped,full):
        for route in case["routes"]:
            assert len(route["stops"])==6
            assert sum(s["exposures"] for s in route["stops"])==case["visits"]
            assert all((s["angle_deg"],s["offset_um"])!=(90,250) for s in route["stops"])
            assert np.isclose(route["total_ms"],route["travel_ms"]+85*case["visits"])
    for a,b in zip(capped["routes"],full["routes"],strict=True):
        assert a["travel_ms"]==b["travel_ms"]
        assert np.isclose(b["delta_ms"],40.648194)


def test_six_stop_approach_rejects_low_standoff_across_trays():
    import hashlib
    import json
    from scripts.check_recovery_approach import final_feed

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-recovery-approach.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    plans = json.loads((data/"workcell-web-400-site-recovery.json").read_text())
    for plan in plans["cases"][1:]:
        start,end = final_feed(plan)
        assert np.allclose(end-start,[1750,0])
    for name,heights in report["results"].items():
        for h in heights:
            assert len(h["rows"])==36
            assert all(r["poses"]==99 for r in h["rows"].values())
            assert h["failing"]==[k for k,v in h["rows"].items() if v["min_gap_um"]<100]
            assert h["failing_targets"]==[k for k in plans["targets"] if k in h["failing"]]
            if name=="workcell.glb" or h["standoff_um"]==931:
                assert not h["failing"]
    low,high = report["results"]["decoded.glb"]
    assert len(low["failing"])==13 and len(low["failing_targets"])==4
    assert sum(r["min_gap_um"]<0 for r in low["rows"].values())==4
    assert low["rows"]["bushing-2-8"]["below_reserve"]==1
    assert np.isclose(high["rows"]["bushing-3-4"]["min_gap_um"],343.818131)


def test_continuous_reserve_includes_projected_clearance_slab():
    from scripts.check_recovery_approach import reserve_bound

    travel = np.array([1750.,0.,0.])
    floor = [[-20000,0,-20000],[30000,0,-20000],[-20000,0,30000]]
    ridge = [[4205,600,0],[4206,600,0],[4205,600,1]]
    mesh = np.array([floor,ridge])
    assert reserve_bound(mesh,travel,931,drift_um=0)["peak_um"]==0
    assert reserve_bound(mesh,travel,931,reserve_um=0)["peak_um"]==0
    assert reserve_bound(mesh,travel,931)["margin_um"]<0


def test_six_stop_approach_covers_archived_tilt_and_continuous_drift():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-recovery-tilt.json").read_text())
    for name,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{name}.json").read_bytes()).hexdigest()==digest
    for filename,(height,) in report["results"].items():
        rows = height["rows"]
        assert len(rows)==36 and height["standoff_um"]==931
        assert all(r["poses"]==99 and r["below_reserve"]==0 for r in rows.values())
        assert all(r["continuous"]["margin_um"]>0 for r in rows.values())
        required = max(r["continuous"]["sufficient_standoff_um"] for r in rows.values())
        assert required==(850 if filename=="decoded.glb" else 348)
    decoded = report["results"]["decoded.glb"][0]["rows"]
    assert min(decoded,key=lambda k:decoded[k]["min_gap_um"])=="bushing-3-4"


def test_free_yaw_contains_corner_outside_aligned_square():
    from scripts.check_recovery_approach import reserve_bound

    floor = [[-20000,0,-20000],[30000,0,-20000],[-20000,0,30000]]
    ridge = [[0,600,5500],[1,600,5500],[0,600,5501]]
    mesh = np.array([floor,ridge])
    travel = np.array([1750.,0.,0.])
    assert reserve_bound(mesh,travel,931)["peak_um"]==0
    assert reserve_bound(mesh,travel,931,free_yaw=True)["margin_um"]<0


def test_recovery_circuit_closes_and_checks_every_leg_in_both_orders():
    import hashlib
    import json
    from scripts.check_recovery_routes import paths

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-recovery-routes.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    recovery = json.loads((data/"workcell-web-400-site-recovery.json").read_text())
    for plan in recovery["cases"][1:]:
        for mode,points in paths(plan).items():
            assert np.allclose(points,report["paths_um"][mode])
            assert np.array_equal(points[0],points[-1])
    for mesh,modes in report["results"].items():
        for row in modes.values():
            legs = np.array(row["leg_maxima_um"])
            sites = np.array(list(row["site_maxima_um"].values()))
            assert legs.shape==(7,2) and sites.shape==(36,2)
            assert np.all(legs[:,1]>=legs[:,0]) and np.all(sites[:,1]>=sites[:,0])
            assert legs.max()==sites.max()==(931 if mesh=="decoded.glb" else 348)
            if mesh=="decoded.glb":
                assert row["limiting_sites"]==["bushing-3-4"]
                assert legs[5].tolist()==[850,850]


def test_arbitrary_yaw_witness_straddles_clearance_threshold():
    import hashlib
    import json
    from scripts.check_route_witness import corner_pose

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-route-witness.json").read_text())
    raw = (data/"workcell-web-400-recovery-routes.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report["inputs"]["recovery-routes"]
    routes = json.loads(raw)
    vertex = np.array(report["vertex_um"])
    for mode,path in routes["paths_um"].items():
        a,b = np.array(path[2:4])
        pivot,frame,t = corner_pose(a,b,vertex,881)
        assert 0<t<1 and np.isclose(t,report[mode+"_fraction"])
        assert np.allclose(pivot,report["pivot_at_931_um"])
        assert np.allclose(frame,report["frame"])
        assert np.allclose(frame.T@frame,np.eye(3)) and np.isclose(np.linalg.det(frame),1)
        assert np.isclose(frame[1,1],np.cos(np.deg2rad(2)))
        for case in report["results"]["decoded.glb"]:
            local = (vertex-pivot+[0,931-case["standoff_um"],0])@frame
            assert max(abs(local[[0,2]]))<4000
            assert np.isclose(-local[1],case["normal_gap_um"],atol=1e-7,rtol=0)
    low,high = report["results"]["decoded.glb"]
    assert low["normal_gap_um"]<100<high["normal_gap_um"]
    assert all(c["normal_gap_um"]>680 for c in report["results"]["workcell.glb"])


def test_scheduled_roll_excludes_free_yaw_corner_at_the_witness():
    import hashlib
    import json
    from scripts.check_scheduled_yaw import head_frame

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-scheduled-yaw.json").read_text())
    for name,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{name}.json").read_bytes()).hexdigest()==digest
    witness = json.loads((data/"workcell-web-400-route-witness.json").read_text())
    frame = np.array(witness["frame"])
    rebuilt = head_frame(frame[:,1],report["free_yaw_deg"])
    assert np.allclose(abs(frame.T@rebuilt).sum(axis=0),1)
    assert report["free_yaw_deg"]>67.5
    for row in report["results"]["decoded.glb"]:
        observed = row["witness"]
        assert 45<=observed["yaw_deg"]<=67.5
        assert observed["decoded_vertex_outside_um"]>0
        assert observed["gap_um"]>100>witness["results"]["decoded.glb"][0]["normal_gap_um"]
        if row["sequence"]!="simultaneous_start":
            assert 100<row["continuous_min_um"]<=row["sampled_minimum"]["gap_um"]


def test_yaw_enclosure_contains_rotated_corners_and_caps_at_circumradius():
    from scripts.check_scheduled_yaw import yaw_half_width

    for span in (0,1,-22.5,90,170):
        angles = np.deg2rad(np.linspace(-span/2,span/2,101))
        corners = 4000*(abs(np.cos(angles))+abs(np.sin(angles)))
        assert corners.max()<=yaw_half_width(span)+1e-9
    assert np.isclose(yaw_half_width(180),4000*np.sqrt(2))


def test_concurrent_bounds_include_residual_roll_and_tighten_sampled_minimum():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-scheduled-bounds.json").read_text())
    prior = json.loads((data/"workcell-web-400-scheduled-yaw.json").read_text())
    assert report["inputs"]==prior["inputs"]
    for name,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{name}.json").read_bytes()).hexdigest()==digest
    for coarse,fine in report["results"].values():
        assert [r["phase"] for r in fine["phases"]]==["translation","remaining_roll"]
        assert np.isclose(sum(r["duration_ms"] for r in fine["phases"]),500)
        for a,b in zip(coarse["phases"],fine["phases"],strict=True):
            assert 100<a["lower_um"]<=b["lower_um"]<=b["upper_um"]
    move,roll = report["results"]["decoded.glb"][-1]["phases"]
    assert move["upper_um"]-move["lower_um"]<.04
    assert move["upper_um"]<prior["results"]["decoded.glb"][-1]["sampled_minimum"]["gap_um"]
    assert roll["lower_um"]>376


def test_corner_slab_detects_lateral_drift_near_a_rotating_tip():
    from scripts.check_scheduled_yaw import slab_margin

    floor = [[-20000,0,-20000],[30000,0,-20000],[-20000,0,30000]]
    ridge = [[4190,583,3990],[4191,583,3990],[4190,583,3991]]
    tri = np.array([floor,ridge])
    p = np.array([0.,880.,0.])
    assert slab_margin(tri,p,p,0,0,0)>0
    assert slab_margin(tri,p,p,0,0,200)<0
    assert slab_margin(tri,p,p,-5,5,0)<0


def test_scheduled_slab_covers_tilt_and_drift_in_both_phases():
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-scheduled-slab.json").read_text())
    prior = json.loads((data/"workcell-web-400-scheduled-bounds.json").read_text())
    assert report["inputs"]==prior["inputs"]
    assert report["standoff_um"]==930 and report["reserve_um"]==100
    for rows in report["results"].values():
        assert [r["drift_um"] for r in rows]==[0,100,200]
        margins = np.array([[p["margin_um"] for p in r["phases"]] for r in rows])
        assert margins.shape==(3,2) and np.all(margins>0)
        assert np.all(np.diff(margins,axis=0)<=1e-8)
    move,roll = report["results"]["decoded.glb"][-1]["phases"]
    assert np.isclose(move["margin_um"],.934339118)
    assert roll["margin_um"]>132


def test_scheduled_circuit_serial_orders_differ_under_drift():
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-yaw-circuit.json").read_text())
    prior = json.loads((data/"workcell-web-400-scheduled-slab.json").read_text())
    assert report["inputs"]==prior["inputs"]
    for mesh,rows in report["results"].items():
        assert len(rows)==9
        for row in rows:
            assert len(row["legs"])==7
            assert row["margin_um"]==min(min(leg.values()) for leg in row["legs"])
            if row["sequence"]=="simultaneous_start":
                case, = [r for r in prior["results"][mesh] if r["drift_um"]==row["drift_um"]]
                assert row["legs"][2]=={p["phase"]:p["margin_um"] for p in case["phases"]}
            if row["margin_um"]<0:
                assert mesh=="decoded.glb" and row["sequence"]=="translate_first" and row["drift_um"]==200
    failed, = [r for r in report["results"]["decoded.glb"] if r["margin_um"]<0]
    assert -1<failed["legs"][2]["translation"]<0<failed["legs"][2]["stationary_roll"]


def test_refined_corner_still_flags_a_reachable_high_point():
    from scripts.check_corner_refinement import refine

    floor = [[-20000,0,-20000],[30000,0,-20000],[-20000,0,30000]]
    ridge = [[3995,583,3995],[3996,583,3995],[3995,583,3996]]
    tri = np.array([floor,ridge])
    result = refine(tri,np.zeros(2),np.zeros(2),0,drift=0,divisions=4)
    assert result["margin_um"]<0


def test_corner_refinement_closes_translate_first_bound():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-corner-refinement.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    cases = report["results"]["decoded.glb"]
    assert cases[0]["margin_um"]<0
    for case in cases[1:]:
        assert case["interior_margin_um"]>=case["margin_um"]==.09
        assert case["conditional_corner_margin_um"]>=.09
        assert case["tiles"]*case["tile_um"]**2==4*16**2


def test_yaw_error_witness_within_drift_budget_misses_reserve_only_at_930():
    import hashlib
    import json
    import pytest
    from scripts.check_corner_refinement import yaw_witness

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-yaw-error.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    routes = json.loads((data/"workcell-web-400-recovery-routes.json").read_text())
    vertex = np.array(json.loads((data/"workcell-web-400-route-witness.json").read_text())["vertex_um"])
    a,b = np.array(routes["paths_um"]["serial"][2:4])
    with pytest.raises(ValueError,match="drift"):
        yaw_witness(a,b,vertex,67.5)
    pivot,frame,fraction,drift = yaw_witness(a,b,vertex,67.65)
    assert np.allclose(pivot,a+(b-a)*fraction+drift)
    assert np.allclose(drift,report["drift_um"]) and max(abs(drift))<200
    assert np.allclose(frame.T@frame,np.eye(3))
    low,high = report["results"]["decoded.glb"]["witness"]
    assert 0<low["gap_um"]<100<high["gap_um"]
    for row in (low,high):
        local = (vertex-[pivot[0],row["standoff_um"]-50,pivot[1]])@frame
        assert max(abs(local[[0,2]]))<4000
        assert np.isclose(-local[1],row["gap_um"],atol=1e-7,rtol=0)
    bounds = report["results"]["decoded.glb"]["bounds"]
    assert max(r["error_deg"] for r in bounds if r["margin_um"]>=0)==.025


def test_rotation_order_replays_yaw_error_and_preserves_slab():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-yaw-budget.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    prior = json.loads((data/"workcell-web-400-yaw-error.json").read_text())
    for mesh,rows in report["results"].items():
        paired = report["same_position"][mesh]
        original = prior["results"][mesh]["witness"][0]["gap_um"]
        assert np.isclose(paired["translate_first"]["normal_gap_um"],original)
        assert paired["rotate_first"]["normal_gap_um"]>230
        assert len(rows)==9
        for row in rows:
            assert len(row["legs"])==7 and row["drift_um"]==200
            assert row["yaw_error_deg"] in (.15,1,5)
            missed = [i for i,leg in enumerate(row["legs"]) if min(leg.values())<0]
            assert missed==([2] if mesh=="decoded.glb" and row["sequence"]=="translate_first" else [])


def test_yaw_readings_reproduce_direction_loss_and_mesh_control():
    import hashlib
    import json
    from itertools import combinations

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-yaw-readings.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    plan = json.loads((data/"workcell-web-400-site-recovery.json").read_text())
    assert report["targets"]==plan["targets"] and report["standoff_um"]==930
    assert sum(report["counts"])==18 and len(report["stops"])==6
    for filename,parts in report["results"].items():
        assert set(parts)==set(plan["targets"])
        for part,rows in parts.items():
            assert [r["error_deg"] for r in rows]==[0,-.15,.15,-1,1,-5,5]
            for row in rows:
                totals = {}
                for (angle,_),hits,n in zip(report["stops"],row["minima"],report["counts"],strict=True):
                    totals[angle] = totals.get(angle,0)+hits*n
                assert len(totals)==5 and row["retained"]==min(map(sum,combinations(totals.values(),3)))
                if filename=="workcell.glb":
                    assert not any(row["minima"])
            if filename=="decoded.glb":
                from scripts.check_site_omission import retained

                worst = [min(v) for v in zip(*(r["minima"] for r in rows),strict=True)]
                assert retained(worst,report["stops"],report["counts"])==4
                if part=="bushing-2-5":
                    assert [r["retained"] for r in rows]==[8,8,8,4,8,4,8]


def test_height_reference_changes_counts_with_identical_scene_rays():
    import hashlib
    import json
    from scripts.check_yaw_height import score

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-yaw-height.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    assert report["stop"]==[180,-750] and report["gate_um"]==225
    for filename,rows in report["results"].items():
        assert len(rows)==21
        for row in rows:
            if row["shift_um"]==0:
                assert row["known"]==row["nominal"]
            if filename=="decoded.glb":
                assert row["known"]["site"]==3
                assert row["known"]["min_hits"]==(1 if row["yaw_deg"] in (-1,-5) else 2)
                if row["shift_um"]==50:
                    assert row["nominal"]["min_hits"]==0
            else:
                assert row["known"]["min_hits"]==row["nominal"]["min_hits"]==0
    values = np.array(report["full_scene_um"]["decoded.glb"])[None,None,:]
    for key,error,n in (("known",0,2),("nominal",50,0)):
        actual = score(values-error,report["site_ids"],[[180,2]],[[35,-30]],225)
        assert actual["min_hits"]==n
        assert actual==report["results"]["decoded.glb"][2][key]


def test_height_budget_matches_fourth_reading_in_every_direction_triple():
    import hashlib
    import json
    from itertools import combinations
    from scripts.check_height_budget import rank_floor

    # Rank each exposure before minimizing. The strongest site can change.
    assert rank_floor(np.array([[10,2],[1,9]])).tolist()==[9,1]
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-height-budget.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    for filename,parts in report["results"].items():
        assert len(parts)==11
        for row in parts.values():
            directions = {}
            for (angle,_),n,ranks in zip(report["stops"],report["counts"],row["rank_floors_um"],strict=True):
                directions.setdefault(angle,[]).extend(ranks*n)
            fourth = min(sorted(a+b+c,reverse=True)[3] for a,b,c in combinations(directions.values(),3))
            if filename=="decoded.glb":
                assert fourth>225 and fourth-225==row["exclusive_error_um"]
                assert row["baseline"]==4
            else:
                assert row["peak_um"]<=175 and row["baseline"]==0
                assert row["exclusive_error_um"] is None
    from scripts.check_height_budget import recovery
    assert report["recovery"]==recovery(report)
    plan = report["recovery"]["one_um"]
    assert plan["counts"]==[4,2,2,4,4,4] and plan["best_with_fewer_visits"]==10
    assert report["recovery"]["missing_at_two_um"]==["bushing-2-1"]
    parts = report["results"]["decoded.glb"]
    assert min(parts,key=lambda k:parts[k]["exclusive_error_um"])=="bushing-2-6"
    assert .782<parts["bushing-2-6"]["exclusive_error_um"]<.783


def test_height_recovery_replaces_one_stop_and_covers_all_directions():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-height-recovery.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    assert report["optimistic_retained"]==0 and report["unused"]==[[90,250],[180,1000]]
    assert [s for s,v in zip(report["candidates"],report["screen"],strict=True) if max(v)>227]==[[0,-1000]]
    plan, = report["plans"]
    assert plan["counts"]==[0,2,2,4,4,4,4] and plan["active_stops"]==6
    assert all(max(v[0])<175 for v in report["results"]["workcell.glb"].values())
    # Independently sum by direction, then discard the strongest two.
    choices = np.indices((5,)*7,dtype=np.int16).reshape(7,-1).T
    confirmed = np.zeros(len(choices),dtype=int)
    for name,base in report["minima"].items():
        ranks, = report["results"]["decoded.glb"][name]
        hits = choices*(base+[sum(x>227 for x in ranks)])
        totals = np.stack((hits[:,0]+hits[:,6],hits[:,1]+hits[:,2],*hits[:,3:6].T),axis=1)
        confirmed += np.sort(totals,axis=1)[:,:3].sum(axis=1)>=4
    assert confirmed[(choices==plan["counts"]).all(axis=1)].item()==11
    assert confirmed[choices.sum(axis=1)<20].max()==plan["best_with_fewer_visits"]==10


def test_relocated_closed_circuit_clearance_and_timing():
    import hashlib
    import json
    from scripts.check_relocated_route import reroute

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-relocated-route.json").read_text())
    inputs = {}
    for key,digest in report["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    assert reroute(inputs["height-recovery"],inputs["site-recovery"],inputs["dropout-travel"])==report["routes"]
    for route in report["routes"]:
        assert route["stops"][0]==dict(angle_deg=0,offset_um=-1000,exposures=4)
        assert sum(s["exposures"] for s in route["stops"])==20
        assert 6<route["same_count_delta_ms"]<7
        assert np.isclose(route["total_ms"],route["travel_ms"]+20*85)
    for filename,sites in report["results"].items():
        assert len(sites)==36
        for name,modes in sites.items():
            for mode,row in modes.items():
                if filename=="decoded.glb" and name=="bushing-3-4":
                    assert -1<row["any_yaw_margin_um"]<0
                    sequences = {r["sequence"]:r for r in row["refined"]}
                    key = "simultaneous_start" if mode=="concurrent" else "rotate_first"
                    legs = sequences[key]["legs"]
                    assert len(legs)==7 and .934<min(min(t.values()) for t in legs)<.935
                    if mode=="serial":
                        assert sequences["translate_first"]["margin_um"]<0
                else:
                    assert row["any_yaw_margin_um"]>80


def test_relocated_occlusion_detects_front_surface_and_preserves_archived_ranks():
    import hashlib
    import json
    from scripts.check_relocated_occlusion import cast

    x = z = np.array([[0.]])
    surface = np.array([[[-2.,-10.,-2.],[2.,-10.,-2.],[0.,-10.,2.]]])
    assert cast(surface,np.eye(3),x,z).item()==-10
    for layers in ((surface,surface+[0,3,0]),(surface+[0,3,0],surface)):
        assert cast(np.concatenate(layers),np.eye(3),x,z).item()==-7
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-relocated-occlusion.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    prior = json.loads((data/"workcell-web-400-height-recovery.json").read_text())
    assert report["site_ids"]==[0,1,2,3,6]
    assert set(report["results"])=={"workcell.glb","decoded.glb"}
    for filename,parts in report["results"].items():
        assert len(parts)==11 and set(parts)==set(prior["results"][filename])
        for name,row in parts.items():
            assert row["rays"]==7*33*21*21*5
            assert np.hypot(report["max_radius_um"],row["far_um"])<6000
            assert row["changed"]==0 and row["max_delta_um"]==0
            expected, = prior["results"][filename][name]
            assert np.allclose(row["floor_um"],expected,atol=1e-9,rtol=0)


def test_six_stop_full_scene_decisions_after_direction_loss():
    import hashlib
    import json
    from scripts.check_site_omission import retained

    data = REFERENCE.parent
    def read(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())
    report = read("remaining-occlusion")
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    plan = read("height-recovery")
    choice, = plan["plans"]
    views = report["views"]+[dict(stop=choice["stop"],**read("relocated-occlusion"))]
    stops = [s for s,n in zip(plan["stops"]+[choice["stop"]],choice["counts"],strict=True) if n]
    assert [v["stop"] for v in views]==stops
    counts = [n for n in choice["counts"] if n]
    for filename in ("workcell.glb","decoded.glb"):
        for name in plan["minima"]:
            minima = []
            for view in views:
                row = view["results"][filename][name]
                assert row["rays"]==7*33*21*21*len(view["site_ids"])
                assert np.hypot(view["max_radius_um"],row["far_um"])<6000
                assert row["changed"]==0 and row["max_delta_um"]==0
                assert row["rank_delta_um"]<1e-9
                minima.append(sum(x>227 for x in row["floor_um"]))
            assert retained(minima,stops,counts)==(0 if filename=="workcell.glb" else 4)


def test_shared_bias_preserves_sign_and_bounds_independent_spot_errors():
    import hashlib
    import json
    from scripts.check_shared_height import scores

    # Opposite signs cannot both be suppressed by one shared shift.
    stops = [(a,0) for a in (0,90,180)]
    views = [np.array([[226.,-226.]])]*3
    assert scores(views,stops,[4]*3,[-1,0,1])==[4,8,4]
    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-shared-height.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    assert report["bias_um"]==list(range(-50,51)) and report["error_um"]==list(range(51))
    for filename,parts in report["results"].items():
        assert len(parts)==11
        for row in parts.values():
            shared,independent = row["shared"],row["independent"]
            assert len(shared)==101 and len(independent)==51
            assert independent==sorted(independent,reverse=True)
            assert shared[50]==independent[0]
            for e,v in enumerate(independent):
                assert v<=min(shared[50-e:51+e])
            if filename=="workcell.glb":
                assert not any(shared)
            else:
                assert independent[2]==4
    parts = report["results"]["decoded.glb"]
    assert [name for name,v in parts.items() if v["shared"][53]<4]==["bushing-2-1"]
    assert all(v["shared"][47]>=4 for v in parts.values())
    assert parts["bushing-2-5"]["shared"][35]<4<=parts["bushing-2-5"]["shared"][30]
    assert sum(v["independent"][25]>=4 for v in parts.values())==4


def test_bias_events_include_exact_ties_and_submicron_failure_windows():
    from scripts.check_shared_height import bias_events,scores

    stops = [(a,0) for a in (0,90,180)]
    views = [np.array([[-225.,225.]])]*3
    assert bias_events(views,stops,[4]*3)==[[0,0]]
    assert bias_events(views,stops,[1]*3)==[[-50,50]]
    views = [np.array([[-225.25,224.5],[-224.,226.]])]*3
    assert bias_events(views,stops,[4]*3)==[[-1,-1],[.25,.5]]
    grid = np.arange(-50,50.125,.125)
    scores_at = scores(views,stops,[4]*3,grid)
    assert [x for x,v in zip(grid,scores_at) if v<4]==[-1,.25,.375,.5]


def test_continuous_bias_intervals_match_every_integer_replay():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-bias-events.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    baseline = json.loads((data/"workcell-web-400-shared-height.json").read_text())
    intervals = report["closed_failure_intervals_um"]
    for filename,parts in baseline["results"].items():
        for name,row in parts.items():
            failed = intervals[filename][name]
            assert [any(a<=x<=b for a,b in failed) for x in baseline["bias_um"]]==[v<4 for v in row["shared"]]
    decoded = intervals["decoded.glb"]
    assert all(not any(a<=0<=b for a,b in v) for v in decoded.values())
    assert min((a,k) for k,v in decoded.items() for a,b in v if a>0)==(2.6470316638776694,"bushing-2-1")
    assert max((b,k) for k,v in decoded.items() for a,b in v if b<0)==(-9.438886274198467,"bushing-2-5")


def test_twenty_exposures_at_six_stops_against_uncapped_direction_triples():
    import hashlib
    import json
    from itertools import combinations
    from scripts.check_shared_height import allocation_study

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-bias-allocations.json").read_text())
    for key,digest in r["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    assert r["allocations"]==11628 and len(r["events"])==11
    assert allocation_study(r["stops"],r["counts"],r["events"])=={k:v for k,v in r.items() if k!="inputs"}
    choices = np.array([np.diff((0,*c,20)) for c in combinations(range(1,20),5)])
    assert r["stops"]==[[90,-750],[90,1000],[180,-750],[270,250],[292.5,-250],[0,-1000]]
    limits = np.full((len(choices),2),np.inf)
    for rows in r["events"].values():
        for b,v in rows:
            hits = choices*v
            directions = [hits[:,0]+hits[:,1],*hits[:,2:].T]
            failed = np.minimum.reduce([a+c+d for a,c,d in combinations(directions,3)])<4
            if b<=0:
                limits[failed,0] = np.minimum(limits[failed,0],-b)
            if b>=0:
                limits[failed,1] = np.minimum(limits[failed,1],b)
    assert (limits[:,0]>0).sum()==r["passing_zero"]
    for entry in r["frontier"]:
        pair = entry["loss_magnitudes_um"]
        assert (limits==pair).all(axis=1).sum()==entry["allocations"]
        assert not ((limits>=pair).all(axis=1)&(limits>pair).any(axis=1)).any()
    assert r["passing_zero"]==21
    assert r["original"]==r["saturated"]
    assert r["frontier"]==[dict(loss_magnitudes_um=r["original"],allocations=1,example=r["counts"])]
    for name,bias in (("bushing-2-1",r["original"][1]),("bushing-2-5",-r["original"][0])):
        v = dict(r["events"][name])[bias]
        assert len({stop[0] for stop,hits in zip(r["stops"],v) if hits})==2


def test_new_direction_screen_never_improves_on_its_level_control():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-sixth-direction.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    old = json.loads((data/"workcell-web-400-bias-allocations.json").read_text())
    directions = {a for a,_ in old["stops"]}
    assert report["stops"]==[[a,x] for a in np.arange(0,360,11.25) if a not in directions
                             for x in range(-1000,1001,250)]
    eligible = [i for i,row in enumerate(report["nominal_um"]) if min(row)>235]
    assert report["eligible"]==[report["stops"][i] for i in eligible]
    for j,target in enumerate(report["targets"]):
        src = report["floor_um"]["workcell.glb"][target]
        decoded = report["floor_um"]["decoded.glb"][target]
        assert max(src)<175
        assert all(0<=v<=report["nominal_um"][i][j] for i,v in zip(eligible,decoded,strict=True))
    floors = np.array([report["floor_um"]["decoded.glb"][n] for n in report["targets"]]).min(axis=0)
    assert len(eligible)==63 and (floors>235).sum()==54
    assert report["eligible"][floors.argmax()]==[303.75,1000]
    assert 341.674<floors.max()<341.675


def test_sixth_direction_schedule_replays_every_pair_of_lost_directions():
    import hashlib
    import json
    from itertools import combinations

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-sixth-schedule.json").read_text())
    inputs = {}
    for key,digest in r["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    assert [a for a,x in r["stops"]]==[90,90,180,270,292.5,0,303.75]
    assert all(max(v)<175 for v in r["rank_floors_um"]["workcell.glb"].values())
    refs = inputs["remaining-occlusion"]["views"]+[inputs["relocated-occlusion"]]
    plans = np.indices((5,)*7).reshape(7,-1).T
    plans = plans[plans.sum(axis=1)==20]
    for mode in ("separate","pooled"):
        case = r[mode]
        assert len(plans)==case["plans"]==2415
        limit = 225+case["exclusive_error_um"]
        for gate,key in ((np.nextafter(limit,-np.inf),None),(limit,"best_at_limit"),(235,"best_at_10_um")):
            covered = np.zeros(len(plans),int)
            for name,last in r["rank_floors_um"]["decoded.glb"].items():
                ranks = [ref["results"]["decoded.glb"][name]["floor_um"] for ref in refs]+[last]
                hits = plans*[sum(x>gate for x in row) for row in ranks]
                groups = [hits[:,0]+hits[:,1],*hits[:,2:].T]
                if mode=="pooled":
                    groups[3] += groups.pop()
                worst = np.minimum.reduce([sum(group) for group in combinations(groups,len(groups)-2)])
                covered += worst>=4
            if key:
                assert covered.max()==case[key]
            else:
                assert (covered==11).sum()==case["optimal_count"]
                assert covered[(plans==case["counts"]).all(axis=1)].item()==11


def test_five_stop_scene_depth_clearance_and_cycle_cost():
    import hashlib
    import json
    from scripts.check_relocated_route import optimize_routes

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-five-stop.json").read_text())
    inputs = {}
    for key,digest in report["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    schedule = inputs["sixth-schedule"]
    baseline = inputs["relocated-route"]["routes"]
    assert report["routes"]==optimize_routes(schedule["stops"],schedule["pooled"]["counts"],
                                              baseline,inputs["dropout-travel"])
    for old,new in zip(baseline,report["routes"],strict=True):
        assert len(new["stops"])==5 and all(s["exposures"]==4 for s in new["stops"])
        delta = new["total_ms"]-old["total_ms"]
        assert 168<delta<179 and np.isclose(delta,new["same_count_delta_ms"])
    view = report["new_view"]
    assert view["stop"]==[303.75,1000]
    for filename,sites in report["results"].items():
        assert len(sites)==36 and len(view["results"][filename])==11
        for name,row in view["results"][filename].items():
            assert row["rays"]==509355 and row["max_delta_um"]==0
            assert row["floor_um"]==schedule["rank_floors_um"][filename][name]
        for name,modes in sites.items():
            for mode,row in modes.items():
                if filename=="decoded.glb" and name=="bushing-3-4":
                    assert -1<row["any_yaw_margin_um"]<0
                    cases = {r["sequence"]:r for r in row["refined"]}
                    legs = cases["simultaneous_start" if mode=="concurrent" else "rotate_first"]["legs"]
                    assert len(legs)==6 and .934<min(min(t.values()) for t in legs)<.935
                    if mode=="serial":
                        assert cases["translate_first"]["margin_um"]<0
                else:
                    assert row["any_yaw_margin_um"]>80


def test_schedule_travel_at_equal_robustness_and_fewer_exposures():
    import hashlib
    import json
    import math
    from scripts.check_field_travel import center,motion_time

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-schedule-travel.json").read_text())
    sources = {}
    for key,digest in r["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        sources[key] = json.loads(raw)
    assert sorted(sum(a["counts"]) for a in r["allocations"])==[19]*3+[20]*12
    motion = sources["dropout-travel"]
    for row in r["allocations"]:
        route = r["routes"][row["route_index"]]
        assert route["active"]==[i for i,n in enumerate(row["counts"]) if n]
        assert route["orders"]==math.factorial(len(route["active"]))
        for mode,path in route["modes"].items():
            assert sorted(path["order"])==route["active"]
            stops = [(*r["stops"][i],row["counts"][i]) for i in path["order"]]
            points = [center(0,0)]+[center(a,x) for a,x,n in stops]+[center(0,0)]
            legs = [math.dist(a,b) for a,b in zip(points,points[1:])]
            travel = motion_time(stops,legs,motion["speed_mm_s"],motion["acceleration_mm_s2"],
                                 roll_speed_deg_s=90,roll_acceleration_deg_s2=360,settle_ms=10,
                                 concurrent=mode=="concurrent")
            assert abs(path["total_ms"]-travel*1000-sum(row["counts"])*85)<1e-6
    assert r["best"]["counts"]==[2,1,4,4,0,4,4]
    fastest = min(t["modes"]["concurrent"]["total_ms"] for t in r["routes"])
    assert fastest==r["routes"][r["best"]["route_index"]]["modes"]["concurrent"]["total_ms"]==4024.56525
    for parts in r["clearance"]["results"].values():
        assert len(parts)==36
        for modes in parts.values():
            for mode,seq in (("serial","rotate_first"),("concurrent","simultaneous_start")):
                item = modes[mode]
                if item["any_yaw_margin_um"]<0:
                    assert next(x["margin_um"] for x in item["refined"] if x["sequence"]==seq)>.934


def test_schedule_sensitivity_against_direct_tours_and_break_even():
    import hashlib
    import json
    from scripts.check_field_travel import closed_route

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-schedule-sensitivity.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    prior = json.loads((data/"workcell-web-400-schedule-travel.json").read_text())
    cases = report["cases"]
    assert len(cases)==27
    for case in cases:
        for winner in case["winners"]:
            n = len(case["paths"][winner["path_index"]]["order"])
            assert (n==5)==(winner["settle_ms"]>=case["five_stop_break_even_ms"])
            assert min(winner["fixed_penalty_ms"].values())>=0
    for case in (cases[0],cases[13],cases[-1]):
        settings = dict(roll_speed_deg_s=case["roll_speed_deg_s"],roll_acceleration_deg_s2=360,
                        settle_ms=0,concurrent=True)
        for path in case["paths"]:
            groups = [[((*prior["stops"][i],1),)] for i in path["order"]]
            check = closed_route(groups,case["speed_mm_s"],case["acceleration_mm_s2"],settings)
            assert abs(check["travel_ms"]-path["motion_ms"])<1e-5
    assert cases[13]["five_stop_break_even_ms"]==13.949442
    assert cases[13]["winners"][1]["total_ms"]==4024.56525
    assert cases[13]["winners"][2]["fixed_penalty_ms"]["6"]==1.050558
    assert [max(w["fixed_penalty_ms"][k] for c in cases for w in c["winners"])
            for k in ("5","6")]==[37.005107,65.095813]


def test_fixed_route_clearance_across_all_motion_profiles():
    import hashlib
    import json
    from itertools import product

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-profile-clearance.json").read_text())
    inputs = {}
    for key,digest in r["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    assert r["target"]=="bushing-3-4" and r["standoff_um"]==930
    for n,plan in ((5,inputs["five-stop"]),(6,inputs["schedule-travel"]["clearance"])):
        record = r["results"][str(n)]
        assert record["source_min_um"]>582 and record["other_decoded_min_um"]>80
        assert all(len(sites)==36 for sites in plan["results"].values())
        baseline, = plan["results"]["decoded.glb"][r["target"]]["concurrent"]["refined"]
        profiles = {(c["speed_mm_s"],c["acceleration_mm_s2"],c["roll_speed_deg_s"]):c for c in record["cases"]}
        assert set(profiles)==set(product((50,100,150),(500,1000,1500),(45,90,135)))
        assert profiles[100,1000,90]["leg_margins_um"]==[min(leg.values()) for leg in baseline["legs"]]
        for row in profiles.values():
            legs = row["leg_margins_um"]
            assert len(legs)==n+1 and row["minimum_um"]==min(legs)
            assert .934<row["minimum_um"]<.935


def test_alternate_winner_misses_reserve_inside_tracking_limits():
    import hashlib
    import json
    from scripts.check_field_travel import center
    from scripts.check_return_contact import position

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-alternate-order.json").read_text())
    refs = {}
    for key,digest in r["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        refs[key] = json.loads(raw)
    assert r["reused"]==100 and sum(len(c["winners"]) for c in r["cases"])==8
    assert {c["roll_speed_deg_s"] for c in r["cases"]}=={90,135}
    for c in r["cases"]:
        w = c["witness"]
        assert c["order"]==[5,6,3,2,0] and c["speed_mm_s"]==50 and c["acceleration_mm_s2"]==500
        a,b = np.array([center(303.75,1000),center(270,250)])*1000
        length = np.linalg.norm(b-a)/1000
        f = position(w["time_s"],length,50,500)/length
        yaw = 78.75-position(w["time_s"],33.75,c["roll_speed_deg_s"],360)
        assert np.isclose(f,.605) and np.isclose(yaw,w["yaw_deg"])
        assert max(map(abs,w["drift_um"]))<4 and abs(w["tracking_error_deg"])<=5
        vertex = np.array(refs["route-witness"]["vertex_um"])
        delta = vertex[[0,2]]-(a+f*(b-a)+w["drift_um"])
        angle = np.deg2rad(yaw+w["tracking_error_deg"]+135)
        assert np.allclose(delta,5649.5*np.array([np.cos(angle),np.sin(angle)]))
        gap = (880-vertex[1])*np.cos(np.deg2rad(2))-np.linalg.norm(delta)*np.sin(np.deg2rad(2))
        assert max(abs(np.array(w["vertex_local_um"])[[0,2]]))<4000
        assert 99.77<gap<99.79 and np.isclose(gap,w["normal_gap_um"]["decoded.glb"])
        assert w["normal_gap_um"]["workcell.glb"]>680
        assert all(p["fixed_penalty_ms"]["5"]<p["fixed_penalty_ms"]["6"] for p in c["winners"])


def test_reversing_fastest_tour_preserves_time_and_restores_clearance():
    import hashlib
    import json
    from scripts.check_reverse_order import rank_orders
    from scripts.check_field_travel import center
    from scripts.check_return_contact import position

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-reverse-order.json").read_text())
    refs = {}
    for key,digest in r["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        refs[key] = json.loads(raw)
    assert len(r["cases"])==2
    for case,old in zip(r["cases"],refs["alternate-order"]["cases"],strict=True):
        assert case["order"]==old["order"][::-1]==[0,2,3,6,5]
        assert case["timings"]==rank_orders(refs["schedule-travel"],old,85)
        assert all(row["total_ms"]<row["runner_up_ms"] for row in case["timings"])
        pose = case["paired"]
        distance = np.linalg.norm(np.subtract(center(270,250),center(303.75,1000)))
        assert np.isclose(position(pose["time_s"],distance,50,500)/distance,.395)
        assert pose["drift_um"]==old["witness"]["drift_um"]
        assert abs(pose["vertex_local_um"][0])>4000
        assert old["witness"]["normal_gap_um"]["decoded.glb"]<100<238<pose["normal_gap_um"]["decoded.glb"]
        for filename,parts in case["results"].items():
            assert len(parts)==36
            for name,row in parts.items():
                if row["any_yaw_margin_um"]<0:
                    assert (filename,name)==("decoded.glb","bushing-3-4")
                    result, = row["refined"]
                    assert len(result["legs"])==6 and min(min(v.values()) for v in result["legs"])>.934


def test_reverse_launch_lead_bounds_and_known_failure():
    import hashlib
    import json
    from scripts.check_roll_launch import time_span
    from scripts.check_return_contact import position
    from scripts.check_field_travel import center

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-roll-launch.json").read_text())
    inputs = {}
    for key,digest in r["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    assert time_span(0,32,33.75,90,360)[0]==-np.inf
    assert time_span(31,32,33.75,90,360)[1]==np.inf
    length = np.linalg.norm(np.subtract(center(270,250),center(303.75,1000)))
    assert r["minimum_resolved_um"]>0
    for row,old,reverse in zip(r["cases"],inputs["alternate-order"]["cases"],
                               inputs["reverse-order"]["cases"],strict=True):
        speed = row["roll_deg_s"]
        def lead(i,j,n):
            return 1000*(time_span(j,n,33.75,speed,360)[0]-time_span(i,n,length,50,500)[1])
        assert row["first_unresolved_lead_ms"]==min(lead(i,j,32) for i,j in r["unresolved"])
        refined = row["refined"]
        assert np.isclose(lead(*refined["cell"],512),refined["lead_ms"])
        assert row["first_unresolved_lead_ms"]<refined["lead_ms"]<row["witness_lead_ms"]
        assert refined["lead_ms"]>224
        t = reverse["paired"]["time_s"]+row["witness_lead_ms"]/1000
        assert np.isclose(45+position(t,33.75,speed,360),old["witness"]["yaw_deg"])
        assert np.isclose(row["roll_ms"]-row["move_ms"],row["witness_lead_ms"])
        assert row["normal_gap_um"]["decoded.glb"]<100<row["normal_gap_um"]["workcell.glb"]


def test_launch_bracket_replays_vertex_and_axis_clocks():
    import hashlib
    import json
    from scripts.check_field_travel import center
    from scripts.check_return_contact import position,reach_time
    from scripts.check_scheduled_yaw import head_frame

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-launch-witness.json").read_text())
    inputs = {}
    for key,digest in report["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    vertex = np.array(inputs["route-witness"]["vertex_um"])
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    length = np.linalg.norm(b-a)/1000
    for row,old in zip(report["cases"],inputs["roll-launch"]["cases"],strict=True):
        bound = row["bound"]["lead_ms"]
        assert old["refined"]["lead_ms"]<bound<row["witness_lead_ms"]<bound+3.4
        t = reach_time(length*row["fraction"],length,50,500)
        yaw = 45+position(t+row["witness_lead_ms"]/1000,33.75,row["speed_deg_s"],360)
        assert np.isclose(yaw+row["tracking_error_deg"],row["yaw_deg"])
        assert max(map(abs,row["drift_um"]))<=200 and abs(row["tracking_error_deg"])<=5
        x,z = a+row["fraction"]*(b-a)+row["drift_um"]
        normal = vertex-[x,vertex[1],z]
        normal *= np.sin(np.deg2rad(2))/np.linalg.norm(normal)
        normal[1] = np.cos(np.deg2rad(2))
        local = (vertex-[x,880,z])@head_frame(normal,row["yaw_deg"])
        assert np.allclose(local,row["local_um"]) and max(abs(local[[0,2]]))<4000
        assert np.isclose(-local[1],row["normal_gap_um"]["decoded.glb"])
        assert 99.77<-local[1]<100<row["normal_gap_um"]["workcell.glb"]


def test_launch_factor_replay_requires_all_three_errors_at_the_witness():
    import hashlib
    import json
    from itertools import product
    from scripts.check_field_travel import center
    from scripts.check_scheduled_yaw import head_frame

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-launch-factors.json").read_text())
    inputs = {}
    for key,digest in report["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    pose = inputs["launch-witness"]["cases"][0]
    vertex = np.array(inputs["route-witness"]["vertex_um"])
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    for scales,row in zip(product((0,1),repeat=3),report["rows"],strict=True):
        assert tuple(row["scales"])==scales
        x,z = a+pose["fraction"]*(b-a)+np.array(pose["drift_um"])*scales[:2]
        yaw = pose["yaw_deg"]-(1-scales[2])*pose["tracking_error_deg"]
        local = (vertex-[x,880,z])@head_frame(report["normal"],yaw)
        assert np.allclose(local,row["vertex_um"])
        assert row["gaps_um"]["workcell.glb"]>680
        assert (row["gaps_um"]["decoded.glb"]<100)==all(scales)
    for axis,value in zip(("x","z","yaw"),(192.8322,196.027,4.957105)):
        crossing = report["crossings"][axis]
        assert crossing["pass_gap_um"]>=100>crossing["fail_gap_um"]
        assert crossing["pass_magnitude"]<value<crossing["fail_magnitude"]


def test_tighter_yaw_tracking_delays_but_does_not_remove_launch_loss():
    import hashlib
    import json
    from scripts.check_field_travel import center
    from scripts.check_return_contact import position,reach_time
    from scripts.check_roll_launch import refine_lead

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-launch-tracking.json").read_text())
    refs = {}
    for key,digest in report["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        refs[key] = json.loads(raw)
    distance = np.linalg.norm(np.subtract(center(270,250),center(303.75,1000)))
    for case,old in zip(report["cases"],refs["launch-witness"]["cases"],strict=True):
        t = reach_time(old["fraction"]*distance,distance,50,500)
        rows = case["rows"]
        assert [r["yaw_budget_deg"] for r in rows]==[0,1,2,3,4,4.5,4.9]
        assert all(r["first_unresolved_ms"]>s["first_unresolved_ms"] for r,s in zip(rows,rows[1:]))
        for row in rows:
            yaw = 45+position(t+row["witness_ms"]/1000,33.75,case["speed_deg_s"],360)
            assert np.isclose(yaw+row["yaw_budget_deg"],old["yaw_deg"])
            assert row["first_unresolved_ms"]<row["witness_ms"]
            assert row["original_lead_protected"]==(row["first_unresolved_ms"]>case["original_lead_ms"])
        assert rows[0]["original_lead_protected"] and not rows[-1]["original_lead_protected"]
    import pytest
    with pytest.raises(ValueError):
        refine_lead(None,None,None,None,None,[],32,yaw_error=5.1)


def test_tilted_corner_envelope_contains_actual_near_contact_and_resolves_49():
    import hashlib
    import json
    from scripts.check_launch_corner import corner_envelope,high_vertices

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-launch-corner.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest()==digest
    assert [(r["speed_deg_s"],r["budget_deg"],r["resolved"]) for r in report["cases"]]==[
        (s,e,e<5) for s in (90,135) for e in (4.5,4.9,5)]
    tri = np.array([[[0.,1.,0.],[2.,-1.,0.],[0.,-1.,2.]]])
    assert set(map(tuple,high_vertices(tri,0)))=={(0.,0.),(1.,0.),(0.,1.)}
    peak = json.loads((data/"workcell-web-400-route-witness.json").read_text())["vertex_um"][1]
    inner,scale,pad = corner_envelope(peak)
    assert np.allclose([inner,scale,pad],report["envelope"])
    tested = 0
    for theta in np.deg2rad([1.998,1.999,2.]):
        for angle in np.deg2rad(np.linspace(41,49,17)):
            direction = np.array([np.cos(angle),np.sin(angle)])
            for point in np.array([[4000,4000],[3997,3999],[3992,4000],[3990,3990]]):
                proj = point@direction
                height = 880-proj*np.sin(theta)-100*np.cos(theta)
                if height<=peak:
                    tested += 1
                    actual = point-direction*(proj*(1-np.cos(theta))+100*np.sin(theta))
                    assert sum(point)>=4000+inner and np.linalg.norm(actual-scale*point)<=pad
    assert tested>10


def test_launch_transition_independent_projection_and_boundary_control():
    import hashlib
    import json
    from scripts.check_field_travel import center
    from scripts.check_return_contact import position

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-launch-transition.json").read_text())
    inputs = {}
    for key,digest in report["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    a,b = np.array([center(270,250),center(303.75,1000)])*1000
    v = np.array(inputs["route-witness"]["vertex_um"])
    distance = np.linalg.norm(b-a)/1000
    f = position(report["time_s"],distance,50,500)/distance
    assert np.isclose(f,report["fraction"]) and max(map(abs,report["drift_um"]))<200
    x,z = v[[0,2]]-a-f*(b-a)-report["drift_um"]
    tilt = np.deg2rad(2)
    drop = 880-v[1]
    radial = np.hypot(x,z)
    gap = drop*np.cos(tilt)-radial*np.sin(tilt)
    assert report["resolved_deg"]==4.948 and report["witness_deg"]==4.954
    for row,prior in zip(report["cases"],inputs["launch-witness"]["cases"],strict=True):
        assert row["lead_ms"]==prior["witness_lead_ms"]
        t = report["time_s"]+row["lead_ms"]/1000
        command = 45+position(t,33.75,row["speed_deg_s"],360)
        azimuth = np.arctan2(z,x)-np.deg2rad(command+report["witness_deg"])
        projection = radial*np.cos(tilt)+drop*np.sin(tilt)
        local = [projection*np.cos(azimuth),-gap,projection*np.sin(azimuth)]
        assert np.allclose(local,row["vertex_local_um"],atol=1e-8,rtol=0)
        assert max(abs(local[0]),abs(local[2]))<4000
        assert abs(gap-row["gaps_um"]["decoded.glb"])<1e-8
        assert 99.998<gap<100<=row["control_gap_um"]<row["gaps_um"]["workcell.glb"]


def test_launch_decision_changes_with_one_binary32_step_but_control_survives():
    import hashlib
    import json
    from itertools import product

    data = REFERENCE.parent
    r = json.loads((data/"workcell-web-400-launch-precision.json").read_text())
    inputs = {}
    for key,digest in r["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest()==digest
        inputs[key] = json.loads(raw)
    point = np.array(r["stored_m"])
    assert np.array_equal(point.astype(np.float32),point)
    assert np.array_equal(point*1e6-[870000,787000,-620000],inputs["route-witness"]["vertex_um"])
    assert len(r["position_indices"])==2 and r["corner_count"]==8
    cases = {tuple(row["steps"]):row for row in r["perturbations"]}
    assert set(cases)==set(product((-1,0,1),repeat=3))-{(0,0,0)}
    for steps,row in cases.items():
        assert np.allclose(row["delta_nm"],np.array(steps)*2**-24*1e9)
    assert r["original_um"][0]>100>r["original_um"][1]
    assert cases[0,1,0]["gaps_um"][0]<100<cases[0,-1,0]["gaps_um"][1]
    gaps = np.array([r["original_um"]]+[row["gaps_um"] for row in cases.values()])
    assert (gaps>=100).sum(axis=0).tolist()==[18,10,0]
    assert gaps[:,2].max()<99.85


def test_rigid_bushing_translation_changes_five_degree_decision_at_four_steps():
    import json

    data = REFERENCE.parent
    local = json.loads((data/"workcell-web-400-launch-precision.json").read_text())
    rigid = json.loads((data/"workcell-web-400-rigid-precision.json").read_text())
    assert rigid["inputs"] == local["inputs"]
    assert rigid["target"] == "bushing-3-4"
    assert rigid["corner_count"] == 3*rigid["faces"] == 2874
    assert rigid["original_um"] == local["original_um"]
    for a,b in zip(rigid["perturbations"],local["perturbations"],strict=True):
        assert a["steps"] == b["steps"] and a["delta_nm"] == b["delta_nm"]
        assert np.array_equal(np.array(a["gaps_um"])>=100,np.array(b["gaps_um"])>=100)
    sweep = np.array(rigid["downward_um"])
    assert sweep[0].tolist() == rigid["original_um"]
    assert np.all(np.diff(sweep,axis=0)>0)
    assert (sweep[:,2]>=100).tolist() == [False]*4+[True]*2


def test_matched_bushing_offsets_preserve_gap_loss_across_reserve_crossing():
    import hashlib
    import json

    data = REFERENCE.parent
    study = json.loads((data/"workcell-web-400-placement.json").read_text())
    for key, digest in study["inputs"].items():
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == digest
    launch = json.loads((data/"workcell-web-400-launch-witness.json").read_text())
    assert study["target"] == launch["target"]
    assert study["faces"] == {"workcell.glb": 3072, "decoded.glb": 958}
    assert study["tracking_error_deg"] == launch["cases"][0]["tracking_error_deg"] == 5
    rows = study["rows"]
    assert [r["y_um"] for r in rows] == [-50,-10,-1,-.25,-.2,0,.2,.25,1,10,50]
    for name, gap in launch["cases"][0]["normal_gap_um"].items():
        assert abs(rows[5][name]-gap) < 1e-8
        assert np.all(np.diff([r[name] for r in rows]) < 0)
    assert rows[3]["decoded.glb"] > 100 > rows[4]["decoded.glb"]
    for row in rows:
        assert row["workcell.glb"] > 632
        assert 583 < row["loss_um"] == row["workcell.glb"]-row["decoded.glb"] < 583.23


def test_bushing_rim_ties_and_clipped_cap_reproduce_whole_scene():
    import json
    from scripts.check_bushing_placement import face_gaps

    data = REFERENCE.parent
    paired = json.loads((data/"workcell-web-400-placement.json").read_text())
    report = json.loads((data/"workcell-web-400-surfaces.json").read_text())
    for row in report["rows"]:
        surfaces = row.pop("surfaces")
        for name, groups in surfaces.items():
            cap, wall = groups["cap"], groups["wall"]
            assert cap["gap_um"] == row[name]
            for key, group in groups.items():
                for point in group["witnesses"]:
                    assert (abs(point["normal_y"]) >= np.sqrt(.5)) == (key == "cap")
                    x,y,z = point["local_um"]
                    assert max(abs(x),abs(z)) <= 4000+1e-8
                    assert abs(y+group["gap_um"]) <= 1e-8
            if name == "workcell.glb" or row["y_um"] == -50:
                assert wall["gap_um"] > cap["gap_um"]+33
            else:
                assert len(cap["witnesses"]) == 5 and len(wall["witnesses"]) == 3
                points = [p["local_um"] for p in cap["witnesses"]+wall["witnesses"]]
                assert np.allclose(points,points[0],rtol=0,atol=1e-8)
    assert report == paired
    # No vertex in the footprint, but clipping leaves a valid cap intersection.
    result = face_gaps(np.array([[[-9000.,-7,0],[9000,-7,0],[0,-7,9000]]]), [[0,1,0]])
    assert result["cap"]["gap_um"] == 7
    assert result["wall"] == {"gap_um":None,"witnesses":[]}


def test_overhead_rim_depth_separates_source_cap_from_deeper_returns():
    import hashlib
    from itertools import product
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-rim-depth.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    rows = report["rows"]
    assert [tuple(r["phase_um"]) for r in rows] == list(product(range(0,500,125),repeat=2))
    assert report["resolution"] == [48,32] and report["pitch_um"] == 500
    assert sum(r["maximum_rise_um"] > 25000 for r in rows) == 5
    for r in rows:
        assert r["rays"] == r["common"] > r["source_cap_rays"] >= 28
        assert 2 <= r["cap_above_500_um"] <= 4
        assert 526 < r["cap_max_um"] < 583
        assert r["maximum_rise_um"] >= r["cap_max_um"]
    aligned, = [r for r in rows if r["phase_um"] == [250,250]]
    assert aligned["at_xz_um"] == [0,0]
    assert abs(aligned["cap_max_um"]-(report["vertex_m"][1]-np.float32(.787).item())*1e6) < 1e-6


def test_large_depth_changes_share_one_steep_decoded_face():
    import hashlib
    import json
    from scripts.trace_rim_peaks import intersections
    import trimesh

    data = REFERENCE.parent
    raw = (data/"workcell-web-400-rim-depth.json").read_bytes()
    report = json.loads((data/"workcell-web-400-rim-peaks.json").read_text())
    assert report["depth_sha256"] == hashlib.sha256(raw).hexdigest()
    peaks = [r for r in json.loads(raw)["rows"] if r["maximum_rise_um"]>25000]
    assert len(peaks) == 5
    deeper = []
    for ray,peak in zip(report["rows"],peaks,strict=True):
        assert ray["phase_um"] == peak["phase_um"]
        source,decoded = (ray["hits"][name] for name in ("workcell.glb","decoded.glb"))
        assert 753.9 < source[0]["y_mm"] < 754 and .706 < source[0]["normal_y"] < .708
        assert decoded[0]["face"] == 264 and 0 < decoded[0]["normal_y"] < .014
        assert abs(1000*(decoded[0]["y_mm"]-source[0]["y_mm"])-peak["maximum_rise_um"]) < 1e-5
        if len(decoded)>1:
            assert [h["face"] for h in decoded] == [264,265,266]
            deeper.append(abs(decoded[2]["y_mm"]-source[0]["y_mm"]))
    assert len(deeper) == 4 and max(deeper) < .021
    # Reject the vertical face and return the two horizontal layers from above.
    mesh = trimesh.Trimesh([[0,0,0],[1,0,0],[0,0,1],[0,1,0],[1,1,0],[0,1,1]],
                           [[0,1,2],[0,1,3],[3,4,5]],process=False)
    assert [h["face"] for h in intersections(mesh,np.array([.2,.2]))] == [2,0]
    assert intersections(mesh,np.array([1,1])) == []


def test_steep_wall_is_a_minority_of_each_peak_pixel():
    import hashlib
    import json
    from scripts.check_rim_footprint import projected_fraction

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-rim-footprint.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    peaks = json.loads((data/"workcell-web-400-rim-peaks.json").read_text())
    assert report["pitch_um"] == 500
    for row,peak in zip(report["rows"],peaks["rows"],strict=True):
        assert row["phase_um"] == peak["phase_um"] and row["face"] == 264
        assert .081 < row["projected_fraction"] < .4
        assert [s["n"] for s in row["samples"]] == [32,64,128]
        for s in row["samples"]:
            assert s["paired"] == s["n"]**2
            assert 0 < s["large_on_face"] <= s["visible"]
            assert s["large_on_face"] < s["large"] < .21*s["paired"]
            assert abs(s["visible"]/s["paired"]-row["projected_fraction"]) < .004
        fine = row["samples"][-1]
        assert abs(fine["visible"]/fine["paired"]-row["projected_fraction"]) < .0003
        assert .126 < fine["large"]/fine["paired"] < .20
    tri = np.array([[-1.,0,-1],[1,0,-1],[-1,0,1]])
    assert projected_fraction(tri,[0,0],1) == .5
    assert projected_fraction(tri[::-1],[0,0],1) == .5
    assert projected_fraction(tri,[3,3],1) == 0


def test_rim_pixel_medians_switch_layers_despite_small_paired_median():
    import pytest
    import json
    from scripts.check_rim_footprint import pixel_change

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-pixel-change.json").read_text())
    for row in report["rows"]:
        for sample in row["samples"]:
            source,decoded = sample.pop("above_770_mm")
            assert source < sample["paired"]/2 < decoded
            change = sample.pop("change_mm")
            assert 25 < change["median"] < 32
            assert 3 < change["mean"] < 10
            assert 0 < change["nearest"] < .04
            assert abs(change["paired_median"]) < .016
    assert report == json.loads((data/"workcell-web-400-rim-footprint.json").read_text())
    # One switched return moves the pixel median but leaves most paired rays unchanged.
    src = np.array([.75,.75,.78])
    dst = np.array([.75,.78,.78])
    assert pixel_change(src,dst)["median"] == pytest.approx(30)
    assert pixel_change(src,dst)["paired_median"] == 0
    with pytest.raises(ValueError):
        pixel_change(src,np.array([.75,-np.inf,.78]))


def test_neighborhood_medians_include_reverse_changes_outside_selected_peaks():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-rim-neighborhood.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    depth = json.loads((data/"workcell-web-400-rim-depth.json").read_text())
    peaks = {tuple(r["at_xz_um"]) for r in depth["rows"] if r["maximum_rise_um"]>25000}
    centers = sum(r["rays"] for r in depth["rows"])
    assert centers == 797 and report["threshold_mm"] == 770
    locations = []
    for row,n,total,large in zip(report["rows"],(32,64,128),(20,19,19),(7,17,17),strict=True):
        assert row["n"] == n
        assert row["counts"] == dict(all_centers=centers,selected=5,other=total-5,reverse=11,large=large)
        points = row["switches"]
        locations.append({tuple(p["xz_um"]) for p in points})
        assert len(locations[-1]) == len(points) == total
        assert {tuple(p["xz_um"]) for p in points if p["peak"]} == peaks
        assert sum(abs(p["change_mm"])>25 for p in points) == large
        assert sum(p["change_mm"]<0 and not p["peak"] for p in points) == 11
    assert locations[1] == locations[2]


def test_reverse_rim_sections_place_the_edge_on_opposite_sides_of_pixel_center():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-rim-section.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    fine = json.loads((data/"workcell-web-400-rim-neighborhood.json").read_text())["rows"][-1]
    reverse = {tuple(p["xz_um"]):p["change_mm"] for p in fine["switches"] if p["change_mm"]<0}
    assert report["n"] == fine["n"] == 128
    assert {tuple(r["xz_um"]) for r in report["rows"]} == set(reverse)
    for r in report["rows"]:
        a,b = (r["sections"][name] for name in ("workcell.glb","decoded.glb"))
        assert a["edge_um"][1]-a["edge_um"][0] == 1
        assert -20 <= a["edge_um"][0] < a["edge_um"][1] < 0
        assert b["edge_um"] == [5,6]
        assert a["upper"] > 8192 > b["upper"] == 8064
        assert a["center_mm"] > report["threshold_mm"] > b["center_mm"]
        assert abs(b["median_mm"]-a["median_mm"]-reverse[tuple(r["xz_um"])]) < 1e-6


def test_rim_median_changes_transfer_to_other_bushing_sites_without_recentering():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-rim-sites.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    reference = json.loads((data/"workcell-web-400-rim-section.json").read_text())
    assert report["offsets_um"] == [r["xz_um"] for r in reference["rows"]]
    assert report["n"] == 128 and report["pitch_um"] == 500
    rows = report["rows"]
    assert len({tuple(r["source_center_xz_m"]) for r in rows}) == len(rows) == 36
    control, = [r for r in rows if r["site"] == report["reference"]]
    for name,values in control["median_mm"].items():
        expected = [r["sections"][name]["median_mm"] for r in reference["rows"]]
        assert np.allclose(values,expected,atol=1e-6,rtol=0)
    source,decoded = [np.array([r["median_mm"][name] for r in rows if r!=control])
                      for name in ("workcell.glb","decoded.glb")]
    assert source.shape == (35,11) and np.all(source>770)
    crossed = decoded<=770
    assert crossed.sum()==183 and crossed.any(axis=1).sum()==22
    assert (source-decoded>25).sum()==142


def test_opposite_rim_inspection_preserves_source_heights_and_adds_eight_sites():
    import json

    data = REFERENCE.parent
    original,mirror = [json.loads((data/f"workcell-web-400-rim-{k}.json").read_text())
                       for k in ("sites","mirror")]
    for key in ("inputs","reference","n","pitch_um","threshold_mm"):
        assert original[key] == mirror[key]
    for key in ("anchor_xz_m","offsets_um"):
        assert np.array_equal(np.array(original[key])*[1,-1],mirror[key])
    flags = []
    for a,b in zip(original["rows"],mirror["rows"],strict=True):
        assert a["site"] == b["site"] and a["source_center_xz_m"] == b["source_center_xz_m"]
        if a["site"] == original["reference"]:
            continue
        source = np.array([r["median_mm"]["workcell.glb"] for r in (a,b)])
        decoded = np.array([r["median_mm"]["decoded.glb"] for r in (a,b)])
        assert np.all(source>770) and np.max(abs(source[0]-source[1])) < .000025
        assert np.isfinite(decoded).all()
        flags.append(decoded<=770)
    first,second = np.array(flags).transpose(1,0,2)
    assert (first.sum(),second.sum(),(first&second).sum()) == (183,132,55)
    left,right = first.any(axis=1),second.any(axis=1)
    assert ((left&right).sum(),(left&~right).sum(),(~left&right).sum(),(~left&~right).sum()) == (9,13,8,5)


def test_quarter_turn_rim_strips_add_four_comparison_sites():
    import json

    def read(name):
        return json.loads((REFERENCE.parent/f"workcell-web-400-rim-{name}.json").read_text())
    base = read("sites")
    detected = set()
    for name,expected,added in (("sites",183,22),("mirror",132,8),("east",145,2),("west",129,2)):
        report = read(name)
        for k in ("inputs","reference","threshold_mm","pitch_um","n"):
            assert report[k] == base[k]
        if name in ("east","west"):
            previous = base if name=="east" else read("mirror")
            for k in ("anchor_xz_m","offsets_um"):
                assert np.array_equal(np.array(previous[k])[...,::-1]*[-1,1],report[k])
        hits = set()
        count = 0
        for a,b in zip(base["rows"],report["rows"],strict=True):
            assert a["site"] == b["site"] and a["source_center_xz_m"] == b["source_center_xz_m"]
            if a["site"] == base["reference"]:
                continue
            source = np.array(b["median_mm"]["workcell.glb"])
            assert np.max(abs(source-a["median_mm"]["workcell.glb"])) < .00004
            crossed = (source>770) & (np.array(b["median_mm"]["decoded.glb"])<=770)
            if crossed.any():
                hits.add(b["site"])
            count += crossed.sum()
        assert count == expected and len(hits-detected) == added
        detected.update(hits)
    assert {r["site"] for r in base["rows"]}-detected == {base["reference"],"bushing-1-3"}


def test_rim_non_crossing_control_retains_large_continuous_depth_change():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-rim-control.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-rim-{key}.json").read_bytes()).hexdigest() == digest
    assert len(report["rows"]) == 35
    control, = [r for r in report["rows"] if r["crossings"] == 0]
    assert (control["site"],control["strip"],control["index"]) == ("bushing-1-3","east",8)
    assert 4.80 < control["minimum_margin_mm"] < 4.81
    assert min(r["drop_mm"] for r in report["rows"] if r["crossings"]) > 20
    source,decoded = (report["samples"][name] for name in ("workcell.glb","decoded.glb"))
    for a,b,n in zip(source,decoded,(32,64,128,256,512),strict=True):
        assert a["n"] == b["n"] == n
        drop = np.mean(a["middle_mm"])-np.mean(b["middle_mm"])
        if n == 32:
            assert a["above"] == n*n//2 and drop < 0
        else:
            assert a["above"] > n*n//2 and b["above"] > n*n//2
            assert 11.1 < drop < 11.3
        if n == 128:
            assert abs(drop-control["drop_mm"]) < 1e-6


def test_common_camera_shift_flips_source_median_before_decoded_median():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-rim-registration.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    assert report["site"] == "bushing-1-3" and report["pitch_um"] == 500
    results = {}
    for n in (256,512):
        rows = {tuple(r["shift_um"]):r for r in report["rows"] if r["n"]==n}
        assert len(rows) == 25
        assert 11.17 < rows[0,0]["drop_mm"] < 11.19
        assert rows[1,0]["drop_mm"] > 11 and rows[2,0]["drop_mm"] < -20
        assert rows[1,0]["median_mm"]["workcell.glb"] > 770 > rows[2,0]["median_mm"]["workcell.glb"]
        assert rows[2,0]["median_mm"]["decoded.glb"] > 770
        for r in rows.values():
            assert r["drop_mm"] == r["median_mm"]["workcell.glb"]-r["median_mm"]["decoded.glb"]
        results[n] = rows
    assert max(abs(r["drop_mm"]-results[512][key]["drop_mm"]) for key,r in results[256].items()) < .007


def test_flat_bushing_controls_separate_height_bias_from_registration_spread():
    import json

    def read(surface):
        return json.loads((REFERENCE.parent/f"workcell-web-400-{surface}-registration.json").read_text())
    rim = read("rim")
    for surface,offset,level in (("cap",-.004,787),("flange",.004,753)):
        report = read(surface)
        for key in ("site","pitch_um","inputs"):
            assert report[key] == rim[key]
        assert np.allclose(np.subtract(report["center_xz_m"],rim["center_xz_m"]),[offset,0],rtol=0,atol=1e-12)
        for r,ref in zip(report["rows"],rim["rows"],strict=True):
            assert (r["n"],r["shift_um"]) == (ref["n"],ref["shift_um"])
            values = r["median_mm"]
            assert abs(values["workcell.glb"]-level)<.0001
            assert r["drop_mm"] == values["workcell.glb"]-values["decoded.glb"]
        for n in (256,512):
            change = [r["drop_mm"] for r in report["rows"] if r["n"]==n]
            assert len(change)==25 and max(change)<0
            if surface=="cap":
                assert .00123 < np.ptp(change) < .00125 and -.118 < min(change) < -.117
            else:
                assert np.ptp(change)<1e-10 and -.018 < min(change) < -.017


def test_workcell_flat_step_changes_survive_common_height_correction():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-steps.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    rows = report["rows"]
    assert len({r["site"] for r in rows}) == len(rows) == 36
    for row in rows:
        cap,flange = (row["median_mm"][k] for k in ("cap","flange"))
        source,decoded = (cap[k]-flange[k] for k in ("workcell.glb","decoded.glb"))
        assert abs(source-34)<.0002
        assert abs((decoded-source)*1000-row["step_change_um"]) < 1e-8
        for surface,values in row["median_mm"].items():
            assert row["change_um"][surface] == 1000*(values["decoded.glb"]-values["workcell.glb"])
    change = np.array([r["step_change_um"] for r in rows])
    assert (abs(change)>100).sum() == 15 and (change>0).sum() == 13
    assert rows[change.argmin()]["site"] == "bushing-1-6"
    assert np.allclose(np.percentile(change,[0,50,100]),[-473.788,-32.430,245.251],rtol=0,atol=.001)


def test_opposite_bushing_steps_separate_common_and_directional_changes():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-opposite-steps.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    baseline = json.loads((data/"workcell-web-400-steps.json").read_text())
    pairs = []
    for first,second in zip(baseline["rows"],report["rows"],strict=True):
        assert first["site"] == second["site"]
        cap,flange = (second["median_mm"][k] for k in ("cap","flange"))
        source,decoded = (cap[k]-flange[k] for k in ("workcell.glb","decoded.glb"))
        assert abs(source-34)<.0002
        a,b = first["step_change_um"],second["step_change_um"]
        assert abs(b-(decoded-source)*1000)<1e-8
        assert second["common_um"] == (a+b)/2
        assert second["directional_um"] == (a-b)/2
        pairs.append((a,b))
    a,b = np.array(pairs).T
    assert (abs(a+b)>200).sum()==15 and (abs(a-b)>200).sum()==13
    assert ((abs(a)>100)&(abs(b)>100)).sum()==8
    assert ((abs(a)>100)|(abs(b)>100)).sum()==25
    assert (a*b<0).sum()==17


def test_four_bushing_steps_bound_the_error_of_a_common_linear_gradient():
    import hashlib
    import json

    data = REFERENCE.parent
    reports = []
    for key in ("steps","opposite-steps","perpendicular-steps","cross-steps"):
        report = json.loads((data/f"workcell-web-400-{key}.json").read_text())
        for source,digest in report["inputs"].items():
            assert hashlib.sha256((data/f"workcell-web-400-{source}.json").read_bytes()).hexdigest() == digest
        reports.append(report["rows"])
    design = np.array([[1,1,0],[1,-1,0],[1,0,1],[1,0,-1]])
    residuals = []
    for points in zip(*reports,strict=True):
        assert len({r["site"] for r in points})==1
        changes = []
        for point in points:
            cap,flange = (point["median_mm"][key] for key in ("cap","flange"))
            raw,web = (cap[k]-flange[k] for k in ("workcell.glb","decoded.glb"))
            assert abs(raw-34)<.0002
            changes.append(1000*(web-raw))
        fit = np.linalg.lstsq(design,changes,rcond=None)[0]
        error = abs(changes-design@fit)
        assert np.allclose(error,points[-1]["plane_residual_um"],atol=1e-8,rtol=0)
        residuals.append(max(error))
    assert len(residuals)==36 and sum(v>100 for v in residuals)==7
    assert reports[0][np.argmax(residuals)]["site"] == "bushing-1-1"
    assert abs(max(residuals)-265.964)<.001


def test_diagonal_steps_are_held_out_of_the_gradient_fit():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-step-predictions.json").read_text())
    training = []
    for key in ("steps","opposite-steps","perpendicular-steps","cross-steps"):
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == report["inputs"][key]
        training.append(json.loads(raw)["rows"])
    assert report["angles_deg"] == [45,135,225,315]
    basis = np.array([[1,1,0],[1,-1,0],[1,0,1],[1,0,-1]])
    diagonal = np.array([[1,1],[-1,1],[-1,-1],[1,-1]]) / np.sqrt(2)
    errors = []
    for *points,row in zip(*training,report["rows"],strict=True):
        assert all(p["site"]==row["site"] for p in points)
        fit = np.linalg.lstsq(basis,[p["step_change_um"] for p in points],rcond=None)[0]
        prediction = fit[0]+diagonal@fit[1:]
        assert np.allclose(prediction,row["predicted_um"],atol=1e-9,rtol=0)
        assert np.allclose(row["observed_um"]-prediction,row["error_um"],atol=1e-9,rtol=0)
        errors.append(row["error_um"])
    absolute = np.abs(errors)
    assert absolute.shape==(36,4) and (absolute>100).sum()==93
    assert (absolute.max(axis=1)>100).sum()==33
    assert abs(absolute.max()-693.646)<.001


def test_four_direction_subsets_can_match_site_counts_while_missing_step_peaks():
    import hashlib
    from itertools import combinations
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-step-coverage.json").read_text())
    measured = {}
    for key,angle in zip(("steps","perpendicular-steps","opposite-steps","cross-steps","step-predictions"),
                         (0,90,180,270,None),strict=True):
        raw = (data/f"workcell-web-400-{key}.json").read_bytes()
        assert hashlib.sha256(raw).hexdigest() == report["inputs"][key]
        for row in json.loads(raw)["rows"]:
            item = measured.setdefault(row["site"],{})
            if angle is None:
                item.update(zip((45,135,225,315),row["observed_um"],strict=True))
            else:
                item[angle] = row["step_change_um"]
    assert len(measured) == 36
    peaks = {k:max(map(abs,v.values())) for k,v in measured.items()}
    assert sum(p>100 for p in peaks.values()) == report["above_100"] == 34
    for subset,angles in zip(report["subsets"],combinations(range(0,360,45),4),strict=True):
        assert subset["angles_deg"] == list(angles)
        found = {k:max(abs(v[a]) for a in angles) for k,v in measured.items()}
        assert subset["above_100"] == sum(p>100 for p in found.values())
        assert subset["missed"] == [k for k in peaks if found[k]<=100<peaks[k]]
        assert subset["peak_recovered"] == sum(found[k]==peaks[k] for k in peaks)
        assert subset["worst_shortfall_um"] == max(peaks[k]-found[k] for k in peaks)
    assert max(r["peak_recovered"] for r in report["subsets"]) == 26


def test_dense_step_scan_replays_eight_angles_and_checks_start_angle_bias():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-angle-scan.json").read_text())
    for key,digest in report["inputs"].items():
        assert hashlib.sha256((data/f"workcell-web-400-{key}.json").read_bytes()).hexdigest() == digest
    archive = json.loads((data/"workcell-web-400-step-coverage.json").read_text())
    subset, = [s for s in archive["subsets"] if s["angles_deg"]==[0,90,180,270]]
    assert report["site"] == subset["worst_site"] == "bushing-3-1"
    values = np.array(report["step_change_um"])
    assert report["angle_step_deg"]==1 and values.shape==(360,)
    reference = archive["changes_um"][archive["sites"].index(report["site"])]
    assert np.allclose(values[::45],reference,rtol=0,atol=1e-6)
    assert abs(values).argmax()==314 and abs(values[314]+637.298)<.001
    peaks = np.array([max(abs(values[i::45])) for i in range(45)])
    assert (peaks>=.95*max(abs(values))).sum()==4
    assert abs(peaks.min()-139.679)<.001


def test_step_peak_persists_across_three_pixel_widths_on_refined_grid():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-angle-refinement.json").read_text())
    raw = (data/"workcell-web-400-angle-scan.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report["scan_sha256"]
    base = json.loads(raw)
    assert report["site"]==base["site"] and report["n"]==base["n"]==256
    angles = np.array(report["angles_deg"])
    assert np.array_equal(angles,314+np.arange(-40,41)/20)
    changes = {row["pitch_um"]:np.array(row["step_change_um"]) for row in report["rows"]}
    assert set(changes)=={250,500,1000}
    assert np.allclose(changes[500][::20],base["step_change_um"][312:317],atol=1e-6,rtol=0)
    for pitch,angle,minimum in ((250,314.2,-652.608),(500,314.35,-642.343),(1000,314.3,-614.088)):
        values = changes[pitch]
        assert values.shape==angles.shape and np.all(values<0)
        assert angles[values.argmin()]==angle and abs(values.min()-minimum)<.001
        assert values.min()<values[40]<-600


def test_cap_and_flange_reconstruct_every_archived_step_change():
    import json

    def report(name):
        return json.loads((REFERENCE.parent/f"workcell-web-400-angle-{name}.json").read_text())

    components = report("components")
    for row in components["rows"]:
        cap = np.array(row.pop("cap_change_um"))
        flange = np.array(row.pop("flange_change_um"))
        assert cap.shape==flange.shape==(81,)
        assert np.all(cap<0) and np.all(flange>0)
        assert np.allclose(cap-flange,row["step_change_um"],rtol=0,atol=1e-6)
        if row["pitch_um"]==500:
            peak = components["angles_deg"].index(314.35)
            assert abs(cap[peak]+281.836)<.001 and abs(flange[peak]-360.507)<.001
    assert components==report("refinement")


def test_centered_plane_matches_general_least_squares():
    from scripts.scan_step_angles import fit_plane

    grid = (np.arange(8)-3.5)*.0001
    x,z = np.meshgrid(grid,grid)
    depth = .787+.2*x-.1*z+30*x*z
    matrix = np.column_stack((np.ones(depth.size),x.ravel(),z.ravel()))
    coeff = np.linalg.lstsq(matrix,depth.ravel(),rcond=None)[0]
    rms = np.sqrt(np.mean((depth.ravel()-matrix@coeff)**2))*1e6
    expected = coeff[0]*1000,np.degrees(np.arctan(np.linalg.norm(coeff[1:]))),rms
    assert np.allclose(fit_plane(depth,grid),expected,rtol=0,atol=1e-8)
    depth[1,1] = np.nan
    with np.testing.assert_raises(ValueError):
        fit_plane(depth,grid)


def test_plane_fit_changes_314_degree_threshold_at_widest_footprint():
    import json

    def report(name):
        return json.loads((REFERENCE.parent/f"workcell-web-400-angle-{name}.json").read_text())

    planes,base = report("planes"),report("refinement")
    for key in ("scan_sha256","site","n","angles_deg"):
        assert planes[key]==base[key]
    i = planes["angles_deg"].index(314)
    assert len(planes["rows"])==3
    for row,old in zip(planes["rows"],base["rows"],strict=True):
        assert all(row[key]==old[key] for key in old)
        fit = np.array(row["plane_step_change_um"])
        assert fit.shape==(81,) and fit.min() < -600 and fit.max()<0
        assert row["step_change_um"][i]<-600
        assert (fit[i]>-600)==(row["pitch_um"]==1000)
        assert 0<row["flange_max_tilt_deg"]<row["cap_max_tilt_deg"]<21
        assert 0<row["flange_max_rms_um"]<row["cap_max_rms_um"]<54
        if row["pitch_um"]==1000:
            assert abs(fit[i]+593.729)<.001
            assert abs(np.max(abs(fit-row["step_change_um"]))-43.875)<.001


def test_step_thresholds_match_direct_enumeration_at_all_breakpoints():
    import json
    from scripts.compare_step_thresholds import summarize

    raw = (REFERENCE.parent/"workcell-web-400-angle-planes.json").read_bytes()
    report = summarize(raw)
    assert report==json.loads((REFERENCE.parent/"workcell-web-400-angle-thresholds.json").read_text())
    data = json.loads(raw)
    for row,src in zip(report["rows"],data["rows"],strict=True):
        m,p = (-np.array(src[k]) for k in ("step_change_um","plane_step_change_um"))
        counts = {t:np.count_nonzero((m>=t)^(p>=t)) for t in np.union1d(m,p)}
        assert max(counts.values())==row["max_disagreements"]==counts[row["example_threshold_um"]]
        assert row["plane_only"]==[]
        observed = [x for group in row["median_only"] for x in data["angles_deg"]
                    if group["first_deg"]<=x<=group["last_deg"]]
        assert observed==np.array(data["angles_deg"])[(m>=600)^(p>=600)].tolist()
        assert len(observed)=={250:0,500:4,1000:17}[row["pitch_um"]]


def test_step_threshold_boundary_ties_and_reversed_disagreement():
    from scripts.compare_step_thresholds import compare

    row = compare([0,1,2],[600,599,601],[599,600,600],600)
    assert row["median_only"]==[dict(first_deg=0,last_deg=0,samples=1)]
    assert row["plane_only"]==[dict(first_deg=1,last_deg=1,samples=1)]
    assert row["max_disagreements"]==2 and row["example_threshold_um"]==600
    assert compare([0],[600],[600],600)["example_threshold_um"] is None
    with np.testing.assert_raises(ValueError):
        compare([0,1],[600],[599,600],600)


def test_angular_placement_uses_every_estimator_and_complete_windows():
    import json
    from scripts.compare_step_thresholds import placement

    raw = (REFERENCE.parent/"workcell-web-400-angle-planes.json").read_bytes()
    result = placement(raw)
    assert result==json.loads((REFERENCE.parent/"workcell-web-400-angle-placement.json").read_text())
    data = json.loads(raw)
    angles = np.array(data["angles_deg"])
    losses = -np.array([r[k] for r in data["rows"] for k in ("step_change_um","plane_step_change_um")])
    for row in result["rows"]:
        radius = round(row["radius_deg"]*20)
        values = np.lib.stride_tricks.sliding_window_view(losses,2*radius+1,axis=1).min(axis=(0,2))
        assert values[40-radius]==row["nominal_min_um"]
        assert values.max()==row["best_min_um"]
        assert angles[radius+values.argmax()]==row["best_center_deg"]==314.45
        assert sum(r["samples"] for r in row["qualifying_centers"])==np.count_nonzero(values>=600)
    assert result["rows"][2]["qualifying_centers"]==[dict(first_deg=314.45,last_deg=314.45,samples=1)]
    assert not result["rows"][3]["qualifying_centers"]
    data["rows"][0]["step_change_um"].pop()
    with np.testing.assert_raises(ValueError):
        placement(json.dumps(data).encode())


def test_fixed_inspection_window_on_interleaved_rays_and_double_density():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"workcell-web-400-angle-interleave.json").read_text())
    raw = (data/"workcell-web-400-angle-placement.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest()==report["placement_sha256"]
    plan = json.loads(raw)
    window, = [r for r in plan["rows"] if r["radius_deg"]==report["radius_deg"]==.25]
    assert report["center_deg"]==window["best_center_deg"]==314.45
    base = json.loads((data/"workcell-web-400-angle-planes.json").read_text())
    assert report["scan_sha256"]==base["scan_sha256"]
    assert report["site"]==plan["site"]==base["site"]
    angles = report["angles_deg"]
    assert angles==[(12578+i)/40 for i in range(-11,12,2)]
    assert set(angles).isdisjoint(base["angles_deg"])
    assert sorted(r["pitch_um"] for r in report["rows"])==[250,500,1000]
    losses = -np.array([r[k] for r in report["rows"] for k in ("step_change_um","plane_step_change_um")])
    assert losses.shape==(6,12) and report["threshold_um"]==600
    assert abs(losses[:,1:-1].min()-601.143)<.001
    assert (losses[:,0]<600).sum()==1 and np.all(losses[:,-1]>=600)
    control = report["density_control"]
    assert control["n"]==2*report["n"]==512
    row, = [r for r in report["rows"] if r["pitch_um"]==control["pitch_um"]==1000]
    fine = -np.array(control["plane_step_change_um"])
    assert np.max(abs(fine+row["plane_step_change_um"]))<.00051
    assert fine[0]<600 and np.all(fine[1:]>=600)


def test_frozen_angle_is_local_to_selection_bushing():
    import hashlib
    import json

    def raw(key):
        return (REFERENCE.parent/f"workcell-web-400-{key}.json").read_bytes()

    report = json.loads(raw("angle-transfer"))
    assert report["placement_sha256"]==hashlib.sha256(raw("angle-placement")).hexdigest()
    plan = json.loads(raw("angle-placement"))
    selection, = [r for r in plan["rows"] if r["radius_deg"]==.25]
    assert report["angle_deg"]==selection["best_center_deg"]==314.45
    base = json.loads(raw("angle-planes"))
    index = base["angles_deg"].index(report["angle_deg"])
    assert report["selection_site"]==base["site"] and report["n"]==base["n"]
    sites = [r["site"] for r in report["rows"]]
    assert sites==json.loads(raw("step-coverage"))["sites"] and len(set(sites))==36
    others = []
    for row in report["rows"]:
        assert [s["pitch_um"] for s in row["samples"]]==[250,500,1000]
        values = [s[k] for s in row["samples"] for k in ("median_change_um","plane_change_um")]
        if row["site"]==base["site"]:
            expected = [r[k][index] for r in sorted(base["rows"],key=lambda r:r["pitch_um"])
                        for k in ("step_change_um","plane_step_change_um")]
            assert np.allclose(values,expected,rtol=0,atol=1e-6) and max(values)<-600
        else:
            others.append(values)
    changes = np.array(others)
    assert changes.shape==(35,6)
    assert np.all(changes<0,axis=1).sum()==19
    assert np.all(changes>0,axis=1).sum()==16
    assert abs(changes.min()+418.423)<.001 and abs(changes.max()-418.886)<.001


def test_fixed_loss_screen_and_minimal_supplementary_directions():
    import json
    from scripts.compare_step_coverage import loss_screen

    def archive(name):
        return json.loads((REFERENCE.parent/f"workcell-web-400-{name}.json").read_text())

    report = loss_screen(REFERENCE.parent)
    assert report==archive("loss-screen")
    base = archive("step-coverage")
    fixed = {r["site"]:next(s["median_change_um"] for s in r["samples"] if s["pitch_um"]==500)
             for r in archive("angle-transfer")["rows"]}
    assert report["fixed_deg"]==314.45 and report["largest_gap"]["site"]=="bushing-3-4"
    assert [len(row["missed"]) for row in report["rows"]]==[18,20,10,2,0,0]
    for row in report["rows"]:
        limit = -row["threshold_um"]
        by_angle = {angle:{site for site,v in zip(base["sites"],column) if v<=limit}
                    for angle,column in zip(base["angles_deg"],zip(*base["changes_um"]))}
        a = set.union(*by_angle.values())
        b = {site for site,v in fixed.items() if v<=limit}
        assert row["eight_count"]==len(a) and row["fixed_count"]==len(b)
        assert set(row["missed"])==a-b and set(row["fixed_only"])==b-a
        assert row["increases_at_missed_sites"]==sum(fixed[s]>0 for s in a-b)
        valid = []
        for mask in range(256):
            angles = [angle for i,angle in enumerate(by_angle) if mask & (1<<i)]
            if a<=b.union(*(by_angle[k] for k in angles)):
                valid.append(angles)
        assert sorted(c for c in valid if len(c)==min(map(len,valid)))==row["minimum_additions_deg"]


def test_direction_selection_holds_out_whole_trays_and_breaks_ties_before_scoring():
    import json
    from scripts.compare_step_coverage import tray_validation

    data = REFERENCE.parent
    report = tray_validation(data)
    assert report==json.loads((data/"workcell-web-400-tray-validation.json").read_text())
    base = json.loads((data/"workcell-web-400-step-coverage.json").read_text())
    assert len(report["rows"])==12
    for row in report["rows"]:
        threshold,tray = row["threshold_um"],row["held_tray"]
        flags = {angle:{s for s,v in zip(base["sites"],column) if v<=-threshold}
                 for angle,column in zip(base["angles_deg"],zip(*base["changes_um"]))}
        reference = set.union(*flags.values())
        held = reference & {f"bushing-{tray}-{j}" for j in range(9)}
        assert len(held)==row["held_flags"] and len(reference-held)==row["training_flags"]
        valid = {}
        for mask in range(256):
            angles = tuple(a for i,a in enumerate(flags) if mask & (1<<i))
            covered = set().union(*(flags[a] for a in angles))
            if reference-held<=covered:
                valid[angles] = held-covered
        size = min(map(len,valid))
        choices = sorted(c for c in valid if len(c)==size)
        assert len(choices)==row["minimum_sets"] and list(choices[0])==row["chosen_deg"]
        assert valid[choices[0]]==set(row["missed"])
        counts = [len(valid[c]) for c in choices]
        assert [min(counts),max(counts)]==row["miss_range"]
    at200 = [r for r in report["rows"] if r["threshold_um"]==200]
    assert sum(r["held_flags"] for r in at200)==28
    assert all(r["chosen_deg"]==[0,45,180,270,315] and not r["missed"] for r in at200)
    assert max(r["miss_range"][1] for r in at200)==1


def test_intermediate_azimuths_expose_three_losses_missed_by_both_grids():
    import hashlib
    import json

    def raw(key):
        return (REFERENCE.parent/f"workcell-web-400-{key}.json").read_bytes()

    report = json.loads(raw("midpoint-screen"))
    plan = raw("tray-validation")
    assert report["validation_sha256"]==hashlib.sha256(plan).hexdigest()
    base = json.loads(raw("step-coverage"))
    assert report["pitch_um"]==json.loads(raw("steps"))["pitch_um"]==500
    assert report["threshold_um"]==200
    assert report["chosen_deg"]==[0,45,180,270,315]
    assert report["midpoint_angles_deg"]==[22.5+45*i for i in range(8)]
    assert [r["site"] for r in report["rows"]]==base["sites"]
    flags = [set(),set(),set()]
    gaps = {}
    for row,old in zip(report["rows"],base["changes_um"],strict=True):
        new = row["midpoint_changes_um"]
        assert len(new)==8 and np.isfinite(new).all()
        selected = [v for a,v in zip(base["angles_deg"],old) if a in report["chosen_deg"]]
        for sites,key,values in zip(flags,("five","eight","sixteen"),(selected,old,old+new)):
            assert min(values)==row[key+"_min_um"]
            if min(values)<=-200:
                sites.add(row["site"])
        gaps[row["site"]] = min(old)-min(old+new)
    assert flags[0]==flags[1] and len(flags[1])==28
    assert flags[2]-flags[1]=={"bushing-3-3","bushing-3-6","bushing-3-7"}
    assert sum(x>0 for x in gaps.values())==15
    assert abs(max(gaps.values())-327.409)<.001


def test_dense_tray_selection_against_exhaustive_site_bitmasks():
    import json
    from scripts.compare_step_coverage import tray_validation

    data = REFERENCE.parent
    def archive(name):
        return json.loads((data/f"workcell-web-400-{name}.json").read_text())

    report = tray_validation(data,dense=True)
    assert report==archive("dense-trays")
    base,mid = archive("step-coverage"),archive("midpoint-screen")
    sites = base["sites"]
    for threshold,expected in ((100,(35,8)),(200,(31,5)),(300,(19,5))):
        flags = {}
        for i,site in enumerate(sites):
            angles = base["angles_deg"]+mid["midpoint_angles_deg"]
            changes = base["changes_um"][i]+mid["rows"][i]["midpoint_changes_um"]
            for a,v in zip(angles,changes,strict=True):
                flags[a] = flags.get(a,0) | (int(v<=-threshold)<<i)
        subsets = [0]
        for angle in sorted(flags):
            subsets += [covered|flags[angle] for covered in subsets]
        full = subsets[-1]
        folds = [r for r in report["rows"] if r["threshold_um"]==threshold]
        assert [r["held_tray"] for r in folds]==list(range(4))
        assert (full.bit_count(),sum(len(r["missed"]) for r in folds))==expected
        for row in folds:
            held = sum(1<<i for i,s in enumerate(sites) if s.startswith(f'bushing-{row["held_tray"]}-'))
            train = full & ~held
            valid = [i for i,v in enumerate(subsets) if v & train==train]
            size = min(map(int.bit_count,valid))
            shortest = [i for i in valid if i.bit_count()==size]
            assert len(shortest)==row["minimum_sets"]
            def directions(mask):
                return [a for j,a in enumerate(sorted(flags)) if mask & (1<<j)]
            chosen = min(shortest,key=directions)
            assert directions(chosen)==row["chosen_deg"]
            assert row["missed"]==[s for i,s in enumerate(sites) if (full^subsets[chosen]) & (1<<i)]
            counts = [(full^subsets[i]).bit_count() for i in shortest]
            assert row["miss_range"]==[min(counts),max(counts)]


def test_redundant_tray_patterns_and_equal_cost_controls():
    import json
    from scripts.compare_step_coverage import tray_validation

    data = REFERENCE.parent
    def archive(name):
        return json.loads((data/f"workcell-web-400-{name}.json").read_text())

    report = tray_validation(data,dense=True,redundant=True)
    assert report==archive("redundant")
    base,mid = archive("step-coverage"),archive("midpoint-screen")
    for threshold,total in ((100,2),(200,2),(300,2)):
        once,twice = [0],[0]
        for j in range(16):
            values = ([r["midpoint_changes_um"][j//2] for r in mid["rows"]] if j%2
                      else [r[j//2] for r in base["changes_um"]])
            hits = sum(1<<i for i,x in enumerate(values) if x<=-threshold)
            twice += [b | (a & hits) for a,b in zip(once,twice)]
            once += [a | hits for a in once]
        folds = [r for r in report["rows"] if r["threshold_um"]==threshold]
        assert len(folds)==4 and sum(len(r["missed"]) for r in folds)==total
        for row in folds:
            tray = row["held_tray"]
            held = sum(1<<i for i,s in enumerate(base["sites"]) if s.startswith(f"bushing-{tray}-"))
            train = once[-1] & ~held
            repeat = twice[-1] & ~held
            assert row["singleton_training_sites"]==(train^repeat).bit_count()
            eligible = [m for m,v in enumerate(once) if v & train==train]
            valid = [m for m in eligible if twice[m] & repeat==repeat]
            size = min(map(int.bit_count,valid))
            choices = [m for m in valid if m.bit_count()==size]
            assert len(choices)==row["minimum_sets"]
            assert row["chosen_deg"]==min([j*22.5 for j in range(16) if m & (1<<j)] for m in choices)
            hist = [0]*10
            for m in eligible:
                if m.bit_count()==size:
                    hist[(once[-1]^once[m]).bit_count()]+=1
            assert hist==row["equal_size_miss_histogram"] and sum(hist)==row["equal_size_single_cover_sets"]


def test_equal_direction_budget_rotations_replay_all_withheld_trays():
    import json
    from scripts.compare_step_coverage import matched_rotations

    data = REFERENCE.parent
    def archive(name):
        return json.loads((data/f"workcell-web-400-{name}.json").read_text())

    report = matched_rotations(data)
    assert report==archive("matched-rotations")
    base,mid = archive("step-coverage"),archive("midpoint-screen")
    angles = base["angles_deg"]+mid["midpoint_angles_deg"]
    assert sorted(angles)==report["phase_deg"]
    for row,fold in zip(report["rows"],archive("redundant")["rows"],strict=True):
        k = len(fold["chosen_deg"])
        assert k==row["directions"]
        assert row["held_tray"]==fold["held_tray"]
        assert row["threshold_um"]==fold["threshold_um"]
        assert row["selected"]==fold["held_flags"]-len(fold["missed"])
        pattern = [int(i*16/k+.5)*22.5 for i in range(k)]
        assert pattern==row["zero_phase_deg"] and len(set(pattern))==k
        for phase,count in zip(report["phase_deg"],row["fixed_by_phase"],strict=True):
            selected = {(a+phase)%360 for a in pattern}
            recovered = 0
            for i,site in enumerate(base["sites"]):
                if site.startswith(f'bushing-{row["held_tray"]}-'):
                    changes = base["changes_um"][i]+mid["rows"][i]["midpoint_changes_um"]
                    recovered += min(v for a,v in zip(angles,changes) if a in selected)<=-row["threshold_um"]
            assert recovered==count
    rows = [r for r in report["rows"] if r["threshold_um"]==200]
    totals = np.sum([r["fixed_by_phase"] for r in rows],axis=0)
    assert (totals.min(),totals.mean(),totals.max())==(27,29.25,31)
    assert sum(r["selected"] for r in rows)==totals[0]==29


def test_missed_loss_severity_replays_every_phase_and_site():
    import json
    from scripts.compare_step_coverage import missed_losses

    data = REFERENCE.parent
    def archive(name):
        return json.loads((data/f"workcell-web-400-{name}.json").read_text())

    report = missed_losses(data)
    assert report==archive("missed-losses")
    matched = archive("matched-rotations")
    plans = [r for r in archive("redundant")["rows"] if r["threshold_um"]==200]
    counts = [r for r in matched["rows"] if r["threshold_um"]==200]
    base,mid = archive("step-coverage"),archive("midpoint-screen")
    values = -np.stack((base["changes_um"],[r["midpoint_changes_um"] for r in mid["rows"]]),axis=2).reshape(36,16)
    assert [r["phase_deg"] for r in report["rows"]]==[None]+matched["phase_deg"]
    for j,row in enumerate(report["rows"]):
        missed = {r["site"]:r for r in row["misses"]}
        total = sum(r["fixed_by_phase"][j-1] if j else r["selected"] for r in counts)
        assert len(missed)==len(row["misses"])==31-total
        assert row["misses"]==sorted(row["misses"],key=lambda r:-r["reference_loss_um"])
        for site,v in zip(base["sites"],values,strict=True):
            tray = int(site.split("-")[1])
            angles = counts[tray]["zero_phase_deg"] if j else plans[tray]["chosen_deg"]
            indices = (np.array(angles)/22.5).astype(int)
            measured = v[(indices+max(j-1,0))%16].max()
            assert (site in missed)==(measured<200<=v.max())
            if site in missed:
                assert missed[site]["reference_loss_um"]==v.max()
                assert missed[site]["sampled_loss_um"]==measured
    assert abs(max(m["reference_loss_um"] for r in report["rows"] for m in r["misses"])-420.179)<.001


def test_isolated_bushing_step_control_matches_frozen_workcell_angles():
    import hashlib
    import json

    data = REFERENCE.parent
    report = json.loads((data/"bushing-web-415-step-control.json").read_text())
    for name,digest in report["inputs"].items():
        assert hashlib.sha256((data/(name+".json")).read_bytes()).hexdigest()==digest
    base = json.loads((data/"workcell-web-400-step-coverage.json").read_text())
    mid = json.loads((data/"workcell-web-400-midpoint-screen.json").read_text())
    site = report["site"]
    assert site=="bushing-3-0" and report["n"]==256 and report["pitch_um"]==500
    angles = report["angles_deg"]
    assert angles[::2]==base["angles_deg"] and angles[1::2]==mid["midpoint_angles_deg"]
    scene,alone = (np.array(report[k+"_change_um"]) for k in ("workcell","isolated"))
    row, = [r for r in mid["rows"] if r["site"]==site]
    assert np.allclose(scene[::2],base["changes_um"][base["sites"].index(site)],rtol=0,atol=1e-6)
    assert np.allclose(scene[1::2],row["midpoint_changes_um"],rtol=0,atol=1e-6)
    assert alone.shape==(16,) and np.all(np.isfinite(alone))
    assert [a for a,v in zip(angles,scene) if v<=-200]==[45,90,292.5]
    assert angles[alone.argmin()]==67.5 and abs(alone.min()+17.313)<.001
    assert abs(alone.max()-64.899)<.001 and abs(scene.min()+340.032)<.001


def test_bushing_triangle_controls_replay_profile_steps_and_keep_quadric_count():
    import hashlib
    import json
    from scripts.compare_bushing_triangle_counts import preserve_profile
    from scripts.scan_step_angles import measure_steps

    data = REFERENCE.parent
    report = json.loads((data/"bushing-web-415-step-counts.json").read_text())
    raw = (data/"bushing-web-415-step-control.json").read_bytes()
    assert report.pop("paired_sha256")==hashlib.sha256(raw).hexdigest()
    paired = json.loads(raw)
    target = report.pop("site")
    angles = report.pop("angles_deg")
    assert target==paired["site"] and angles==paired["angles_deg"]
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    def ref(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())
    centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in ref("rim-sites")["rows"]}
    for row in report["samples"]:
        values = np.array(row.pop("step_change_um"))
        assert values.shape==(16,) and np.isfinite(values).all()
        if row["method"]=="profile":
            parts = {"workcell.glb":[(target,mesh)],"decoded.glb":[(target,preserve_profile(mesh,row["actual"]))]}
            replay,_ = measure_steps(parts,target,centers,ref("cap-registration"),ref("flange-registration"),
                                     .0005,256,angles)
            assert np.max(abs(replay-values))<1e-6 and np.max(abs(values))<1e-6
        elif row["requested"]==814:
            assert row["actual"]==1126 and values.min()>993 and values.max()>2384
        else:
            assert row["actual"]==2638 and np.max(abs(values))<.004
    assert report==json.loads((data/"bushing-web-415-count-controls.json").read_text())


def test_step_and_full_depth_fit_require_different_geometry():
    import hashlib
    import json
    from scripts.compare_bushing_triangle_counts import preserve_profile
    from scripts.select_clearance_mesh import minimum_radius
    from scripts.scan_step_angles import measure_steps

    data = REFERENCE.parent
    report = json.loads((data/"bushing-web-415-step-fit.json").read_text())
    raw = (data/"bushing-web-415-full-depth.json").read_bytes()
    assert report.pop("depth_sha256")==hashlib.sha256(raw).hexdigest()
    depth = json.loads(raw)
    assert report.pop("pin_diameter_mm")==19.96 and report.pop("max_error_um")==200
    rows = report.pop("comparison")
    assert [r["passes"] for r in rows]==[False,False,False,False,True,True,True]
    for r in rows:
        assert r["passes"]==(r["clearance_um"]>0 and r["max_abs_step_error_um"]<=200)
    for r in rows[:2]:
        assert r["clearance_um"]==depth["results"][r["mesh"]]["full_depth_fixed_radial_clearance_um"]
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    sweep = report.pop("profile_sweep")
    assert [r["sectors"] for r in sweep]==list(range(34,65))
    for row in sweep:
        part = preserve_profile(mesh,24*row["sectors"]-2)
        gap = (minimum_radius(part.triangles[:,:,[0,2]]-depth["axis_xz_m"])*1000-9.98)*1000
        assert abs(gap-row["clearance_um"])<1e-6 and (gap>0)==(row["sectors"]==64)
    assert rows[-1]["triangles"]==len(part.faces)==1534
    def ref(key):
        return json.loads((data/f"workcell-web-400-{key}.json").read_text())
    centers = {r["site"]:np.array(r["source_center_xz_m"]) for r in ref("rim-sites")["rows"]}
    site = report["site"]
    changes,_ = measure_steps({"workcell.glb":[(site,mesh)],"decoded.glb":[(site,part)]},
                              site,centers,ref("cap-registration"),ref("flange-registration"),
                              .0005,256,report["angles_deg"])
    assert max(abs(changes))==rows[-1]["max_abs_step_error_um"]==0
    assert report==json.loads((data/"bushing-web-415-step-counts.json").read_text())


def test_bushing_axis_budget_matches_independent_bore_half_planes():
    import json
    from scripts.check_bushing_axis_budget import compare

    data = REFERENCE.parent
    report = compare(data)
    assert report==json.loads((data/"bushing-web-415-axis-budget.json").read_text())
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    bore = (mesh.vertices.reshape(128,12,3)[:,10,[0,2]]-report["axis_xz_m"])*1e6
    for label,stride,expected in (("source",1,12011),("profile",2,5631)):
        ring = bore[::stride]
        edges = np.roll(ring,-1,axis=0)-ring
        normals = np.column_stack((edges[:,1],-edges[:,0]))
        normals /= np.linalg.norm(normals,axis=1)[:,None]
        slack = abs((normals*ring).sum(axis=1))-report["pin_radius_um"]
        support = abs(normals).sum(axis=1)
        row = report[label]
        assert abs(min(slack)-row["radial_contact_um"])<1e-7
        assert row["square_half_width_nm"]==expected==int(min(slack/support)*1000)
        assert row["remaining_um"]>0>row["next_nm_gap_um"]
        for half,key in ((5,"five_um_gap"),(6,"six_um_gap")):
            assert abs(min(slack-half*support)-row[key])<1e-7


def test_profile_search_matches_independent_corner_reachability():
    import json
    from scripts.check_bushing_axis_budget import profile_search

    data = REFERENCE.parent
    report = profile_search(data)
    assert report==json.loads((data/"bushing-web-415-profile-search.json").read_text())
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    ring = (mesh.vertices.reshape(128,12,3)[:,10,[0,2]]-[.8,-.55])*1e6
    corners = np.array([[x,z] for x in (-6,6) for z in (-6,6)])
    a,b = np.triu_indices(129,1)
    edge = ring[b%128]-ring[a]
    shift = corners-ring[a,None]
    area = shift[:,:,0]*edge[:,None,1]-shift[:,:,1]*edge[:,None,0]
    valid = (b-a<64) & (abs(area).min(axis=1)>9980*np.linalg.norm(edge,axis=1))
    links = np.zeros((129,129),dtype=bool)
    links[a[valid],b[valid]] = True
    reached = np.arange(129)==0
    for _ in range(92):
        reached |= reached@links
    assert not reached[-1] and (reached@links)[-1]
    path = report["indices"]+[128]
    assert len(path)==94 and path[0]==0 and links[path[:-1],path[1:]].all()
    for count in range(64,125):
        ids = np.arange(count+1)*128//count
        assert links[ids[:-1],ids[1:]].all()==(count==124)
    assert report["selected"]["triangles"]==2230 and report["uniform"]["triangles"]==2974
    assert 0<report["selected"]["six_um_gap"]<report["uniform"]["six_um_gap"]
    assert report["step_change_um"]==[0.]*16


def test_pin_growth_tradeoff_reaches_each_radius_with_minimum_faces():
    import json
    from scripts.check_bushing_axis_budget import radius_tradeoff

    data = REFERENCE.parent
    report = radius_tradeoff(data)
    assert report==json.loads((data/"bushing-web-415-radius-tradeoff.json").read_text())
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    ring = (mesh.vertices.reshape(128,12,3)[:,10,[0,2]]-[.8,-.55])*1e6
    a,b = np.triu_indices(129,1)
    shift = np.array([[x,z] for x in (-6,6) for z in (-6,6)])-ring[a,None]
    edge = ring[b%128]-ring[a]
    area = abs(shift[:,:,0]*edge[:,None,1]-shift[:,:,1]*edge[:,None,0])
    gaps = np.full((129,129),-np.inf)
    valid = b-a<64
    gaps[a[valid],b[valid]] = area[valid].min(axis=1)/np.linalg.norm(edge[valid],axis=1)-9980
    assert [r["meridians"] for r in report["rows"]]==list(range(93,129))
    for row in report["rows"]:
        path = sorted(set(range(129))-set(row["omitted"]))
        assert path[0]==0 and path[-1]==128 and len(path)==row["meridians"]+1
        assert row["triangles"]==24*row["meridians"]-2
        assert abs(min(gaps[path[:-1],path[1:]])-row["contact_growth_um"])<1e-6
        # Even allowing fewer edges, no path can improve this radius.
        links = gaps>row["contact_growth_um"]+1e-6
        distance = np.full(129,999)
        distance[0] = 0
        for i in range(128):
            distance[links[i]] = np.minimum(distance[links[i]],distance[i]+1)
        assert distance[-1]>row["meridians"]
    assert [next(r["triangles"] for r in report["rows"] if r["contact_growth_um"]>x)
            for x in (0,.25,.5,1,1.5,2)]==[2230,2302,2494,2686,2878,3070]


def test_profile_entry_separates_bottom_edge_collapse_from_bore_fit():
    import json
    from scripts.check_bushing_profile_entry import compare

    data = REFERENCE.parent
    report = compare(data)
    assert report==json.loads((data/"bushing-web-415-profile-entry.json").read_text())
    cases = {(r["triangles"],r["side"],tuple(r["offset_um"]),r["radius_um"]):r["travel_mm"]
             for r in report["rows"]}
    assert len(cases)==150
    for (faces,side,offset,radius),travel in cases.items():
        if radius==9980:
            assert travel is None
        elif radius==9981:
            assert (travel is not None)==(faces in (2230,2232) and offset!=(0,0))
            if travel:
                assert 3.999<travel[0]<travel[1]<4
        else:
            assert 3.46<travel[0]<travel[1]<3.52 and travel[1]-travel[0]<=1e-5
            if faces in (2232,2688):
                paired = cases[faces-2,side,offset,radius]
                if side=="top":
                    assert paired==travel
                else:
                    assert paired[1]+.02<travel[0]
                opposite = cases[faces,"top",offset,radius]
                assert abs(travel[0]-opposite[0])<.00002


def test_selective_rings_keep_original_bore_and_entry_faces():
    import json
    from scripts.check_bushing_selective_rings import compare,selective_mesh

    data = REFERENCE.parent
    report = compare(data)
    assert report==json.loads((data/"bushing-web-415-selective-rings.json").read_text())
    base = json.loads((data/"bushing-web-415-axis-budget.json").read_text())["source"]
    assert [r["fit"]["triangles"] for r in report["rows"]]==[2048,2512,2816]
    for row in report["rows"]:
        assert row["matched_paths"]==row["paths"]==30 and row["max_abs_step_um"]==0
        assert 32<row["max_flange_chord_error_um"]<33
        assert abs(row["fit"]["six_um_gap"]-base["six_um_gap"])<1e-7
    source = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    reduced = selective_mesh(source,list(range(0,128,2)))
    def bore_faces(mesh):
        radius = np.linalg.norm(mesh.triangles[:,:,[0,2]]-[.8,-.55],axis=2)
        return {tuple(sorted(map(tuple,t))) for t in mesh.triangles[radius.max(axis=1)<.012]}
    assert len(bore_faces(source))==768
    assert bore_faces(source)==bore_faces(reduced)
    with np.testing.assert_raises(ValueError):
        selective_mesh(source,[0,2,2,4])


def test_two_stop_location_cross_checks_bore_facets_and_flange_restoration():
    import json
    from scripts.check_bushing_locators import compare

    data = REFERENCE.parent
    report = compare(data)
    assert report==json.loads((data/"bushing-web-415-locators.json").read_text())
    assert [r["interferences"] for r in report["rows"]]==[64,52,16,0]
    source = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    rings = (source.vertices.reshape(128,12,3)[:,:,[0,2]]-report["axis_xz_m"])*1e6
    flange,bore = rings[:,2],rings[:,10]
    edges = np.roll(bore,-1,axis=0)-bore
    normals = np.column_stack((edges[:,1],-edges[:,0]))
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    normals *= np.sign((bore*normals).sum(axis=1))[:,None]
    first,*_,fixed = report["rows"]
    assert first["faces"]==2048 and fixed["faces"]==2304
    for angle,gap in zip(report["angles_deg"],first["clearance_um"],strict=True):
        t = np.deg2rad(angle)
        basis = np.array([[np.cos(t),np.sin(t)],[-np.sin(t),np.cos(t)]])
        shift = np.linalg.solve(basis,(basis@flange.T).max(axis=1)-(basis@flange[::2].T).max(axis=1))
        expected = ((bore+shift)*normals).sum(axis=1).min()-9980
        assert abs(gap-expected)<1e-6
    assert fixed["max_shift_um"]==0 and min(fixed["clearance_um"])>16.95


def test_flange_preserving_glb_roundtrip():
    import json
    from scripts.check_bushing_selective_rings import compare

    data = REFERENCE.parent
    report = compare(data,roundtrip=True)
    row, = report["rows"]
    assert row["matched_paths"]==row["paths"]==30
    assert row["step_changes_um"]==[0.0]*16
    assert row["orientations"]==256 and row["interferences"]==0
    assert row["max_shift_um"]==row["max_flange_chord_error_um"]==0
    assert row["min_gap_um"]==row["fit"]["radial_contact_um"]>16.95
    assert row["glb_bytes"]<row["baseline_bytes"]
    # Exporter metadata and binary ordering can vary across trimesh versions.
    saved = json.loads((data/"bushing-web-415-roundtrip.json").read_text())
    for item in (report,saved):
        for key in ("glb_sha256","glb_bytes","baseline_bytes"):
            item["rows"][0].pop(key)
    assert report==saved


def test_side_view_bushing_width_matches_direct_barrel_projection():
    import json
    from scripts.check_bushing_silhouette import compare

    data = REFERENCE.parent
    report = compare(data)
    saved = json.loads((data/"bushing-web-415-silhouette.json").read_text())
    assert report["views"]==256
    flange,barrel,*restored = report["rows"]
    assert [r["peak_edge_um"] for r in [flange,*restored]]==[0,0,0]
    source = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    ring = source.vertices.reshape(128,12,3)[:,6,[0,2]]
    angles = np.arange(256)*np.pi/256
    projections = ring@np.array([np.cos(angles),np.sin(angles)])
    loss = (np.ptp(projections,axis=0)-np.ptp(projections[::2],axis=0))*1e6
    assert abs(barrel["peak_width_loss_um"]-loss.max())<1e-6
    assert barrel["width_loss_ge_one_pixel"]=={"10":96,"25":32,"50":0}
    for row,reference in zip(report["rows"],saved["rows"],strict=True):
        for key in ("peak_edge_um","peak_center_um","peak_width_loss_um"):
            assert abs(row[key]-reference[key])<1e-6


def test_chamfer_width_independent_edge_intersection():
    import json
    from scripts.check_bushing_chamfers import compare
    from scripts.check_bushing_selective_rings import selective_mesh

    data = REFERENCE.parent
    report = compare(data)
    saved = json.loads((data/"bushing-web-415-chamfers.json").read_text())
    for row,expected in zip(report["rows"],saved["rows"],strict=True):
        assert row["faces"]==expected["faces"]
        for name,band in row["bands"].items():
            assert abs(band["peak_abs_um"]-expected["bands"][name]["peak_abs_um"])<1e-6
            assert band["over_25_um"]==expected["bands"][name]["over_25_um"]
    first,second = (r["bands"] for r in report["rows"])
    assert [sum(b["over_25_um"] for b in bands.values()) for bands in (first,second)]==[1088,288]
    source = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    reduced = selective_mesh(source,list(range(0,128,2)),retain_flange=True,retain_barrel=True)
    for band in first.values():
        y = band["height_m"]
        t = np.deg2rad(band["angle_deg"])
        def width(mesh):
            a,b = mesh.vertices[mesh.edges_unique].transpose(1,0,2)
            hit = (a[:,1]<y)!=(b[:,1]<y)
            a,b = a[hit],b[hit]
            points = a+(b-a)*((y-a[:,1])/(b[:,1]-a[:,1]))[:,None]
            return np.ptp(points@[np.cos(t),0,np.sin(t)])*1e6
        assert abs(width(source)-width(reduced)-band["signed_loss_um"])<1e-6


def test_staggered_bevel_width_and_center_tradeoff():
    import json
    from scripts.check_bushing_chamfers import compare

    data = REFERENCE.parent
    report = compare(data,staggered=True)
    row, = report["rows"]
    saved, = json.loads((data/"bushing-web-415-staggered.json").read_text())["rows"]
    assert row["faces"]==2820 and row["locator_views"]==256
    assert row["interferences"]==0 and row["min_gap_um"]>16.95
    assert len(row["bands"])*report["lines_per_band"]*report["views"]==15360
    for name,band in row["bands"].items():
        assert band["over_25_um"]==0 and band["peak_abs_um"]<25
        for key in ("peak_abs_um","peak_center_um"):
            assert abs(band[key]-saved["bands"][name][key])<1e-6
    assert row["bands"]["shoulder_bevel"]["peak_center_um"]>11


def test_camera_midpoint_bias_against_bore_half_planes():
    import json
    from scripts.check_bushing_camera_fit import compare

    data = REFERENCE.parent
    report = compare(data)
    saved = json.loads((data/"bushing-web-415-camera-fit.json").read_text())
    assert report["view_pairs"]==128
    assert [r["below_5_um"] for r in report["rows"]]==[31,31,0]
    source = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    bore = (source.vertices.reshape(128,12,3)[:,10,[0,2]]-[.8,-.55])*1e6
    edges = np.roll(bore,-1,axis=0)-bore
    normals = np.column_stack((edges[:,1],-edges[:,0]))
    normals /= np.linalg.norm(normals,axis=1)[:,None]
    for row,reference in zip(report["rows"],saved["rows"],strict=True):
        separation = abs(((bore-row["shift_xz_um"])*normals).sum(axis=1)).min()-9980
        assert abs(separation-row["min_gap_um"])<1e-6
        assert abs(row["min_gap_um"]-reference["min_gap_um"])<1e-6
        assert row["interferences"]==0
    assert report["rows"][-1]["max_offset_um"]==0


def test_pixel_fit_against_explicit_foreground_centers():
    import json
    from scripts.check_bushing_pixel_fit import compare,midpoints

    bounds = np.array([[-47.5,55.3],[-30.625,30.625]])
    for i,(lo,hi) in enumerate(bounds):
        for j,phase in enumerate((np.arange(8)+.5)/8):
            centers = (np.arange(-10,11)+phase)*10
            expected = centers[(centers>=lo)&(centers<=hi)].mean()
            assert midpoints(bounds,10)[i,j]==expected
    report = compare(REFERENCE.parent)
    saved = json.loads((REFERENCE.parent/"bushing-web-415-pixel-fit.json").read_text())
    assert report["views"]*report["phases_per_camera"]**2==8192
    for row,ref in zip(report["rows"],saved["rows"],strict=True):
        assert row["interferences"]==ref["interferences"]
        assert abs(row["min_gap_um"]-ref["min_gap_um"])<1e-6
    counts = {(r["band"],r["model"],r["pitch_um"]):r["interferences"] for r in report["rows"]}
    assert counts["shoulder_bevel","source",5]==0
    assert counts["shoulder_bevel","reduced",5]==403
    for model in ("source","reduced"):
        assert counts["barrel",model,25]==0
        assert counts["barrel",model,50]==4224


def test_subpixel_coverage_fit_with_independent_box_integrals():
    import json
    from scripts.check_bushing_pixel_fit import compare,coverage_midpoints

    bounds = np.array([[-47.52,55.31],[-30.625,30.625]])
    for bits in (2,4,6,8):
        levels = 2**bits-1
        estimates = coverage_midpoints(bounds,10,bits)
        for i,(lo,hi) in enumerate(bounds):
            for j,phase in enumerate((np.arange(8)+.5)/8):
                centers = (np.arange(-10,11)+phase)*10
                overlap = np.maximum(0,np.minimum(hi,centers+5)-np.maximum(lo,centers-5))
                measured = np.rint(overlap/10*levels)/levels
                a,b = np.flatnonzero(measured)[[0,-1]]
                expected = (centers[a]+centers[b]+10*(measured[b]-measured[a]))/2
                assert abs(estimates[i,j]-expected)<1e-10
    data = REFERENCE.parent
    report = compare(data,coverage=True)
    saved = json.loads((data/"bushing-web-415-coverage-fit.json").read_text())
    assert len(report["rows"])==96
    for row,ref in zip(report["rows"],saved["rows"],strict=True):
        assert row["interferences"]==ref["interferences"]
        assert abs(row["min_gap_um"]-ref["min_gap_um"])<1e-6
        if row["bits"]>=6:
            assert row["min_gap_um"]>.33
    assert any(r["bits"]==4 and r["interferences"]>0 for r in report["rows"])


def test_camera_edge_budget_against_four_corner_sweep():
    import json
    from scripts.check_bushing_pixel_fit import compare,coverage_midpoints
    from scripts.check_bushing_camera_fit import load_control
    from scripts.check_bushing_silhouette import edges
    from scripts.select_clearance_mesh import minimum_radius

    data = REFERENCE.parent
    report = compare(data,robust=True)
    saved = json.loads((data/"bushing-web-415-edge-budget.json").read_text())
    for row,ref in zip(report["rows"],saved["rows"],strict=True):
        assert abs(row["contact_um"]-ref["contact_um"])<1e-6
        assert row["vulnerable_at_one_um"]==ref["vulnerable_at_one_um"]
    worst = min(report["rows"],key=lambda r:r["contact_um"])
    assert (worst["model"],worst["band"],worst["pitch_um"])==("reduced","shoulder_bevel",50)
    assert worst["vulnerable_at_one_um"]==1984
    _,plan,source,part,_ = load_control(data)
    a,b,c,_ = worst["indices"]
    angles = np.array([a*180/256,a*180/256+90])
    y = plan["rows"][0]["bands"]["shoulder_bevel"]["height_m"]
    measured = coverage_midpoints(edges(part,y,angles),50,6)[[0,1],[b,c]]
    bias = measured-edges(source,y,angles).mean(axis=1)
    basis = np.column_stack((np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))))
    triangles = (part.triangles[:,:,[0,2]]-[.8,-.55])*1e6
    def corner_gap(e):
        return min(minimum_radius(triangles-np.linalg.solve(basis,bias+[x,z]))-9980
                   for x in (-e,e) for z in (-e,e))
    assert corner_gap(.234)>0>corner_gap(.235)


def test_assembled_barrels_against_isolated_visibility_control():
    import json
    from scripts.check_workcell_barrel_views import compare,section,visible

    data = REFERENCE.parent
    report = compare(data)["workcell.glb"]
    saved = json.loads((data/"workcell-web-400-barrel-views.json").read_text())
    assert report==saved["workcell.glb"]
    cuts = section(trimesh.load_scene(data/"complex-workcell-001.glb",process=False))
    for name,result in report["sites"].items():
        assert not result["visible_deg"] and sum(result["first_blockers"].values())==360
        isolated = visible({name:cuts[name]},name)
        assert isolated["pairs_deg"]==list(range(360))
        wall = np.array([[[-2.,2.],[2.,2.]]])
        one_wall = visible({name:cuts[name],"wall":wall},name)
        assert 0 not in one_wall["visible_deg"] and 180 in one_wall["visible_deg"]


def test_elevated_barrel_views_with_wall_and_full_assembly():
    import json
    from scripts.check_workcell_elevation import clear_angles,compare

    # At z=0.1 m a 50 mm wall above the probe cuts off elevations below atan(0.5).
    segments = np.array([[[-.019,0],[.019,0]]])
    wall = np.array([[[-1.,.7,.1],[1.,.7,.1],[1.,.82,.1]],
                     [[-1.,.7,.1],[1.,.82,.1],[-1.,.82,.1]]])
    assert clear_angles(wall,segments,0,[0,26,27,60]).tolist()==[False,False,True,True]
    data = REFERENCE.parent
    saved = json.loads((data/"workcell-web-400-elevation.json").read_text())
    report = compare(data)["workcell.glb"]
    assert report==saved["workcell.glb"]
    for site,rows in report["sites"].items():
        assert rows[0]["views"]==0
        for row in rows:
            if row["elevation_deg"]==30:
                assert 180 in row["pair_starts_deg"]
                assert 190 in row["pair_starts_deg"]


def test_fixed_workcell_rays_signed_depth_and_source_hits():
    import json
    from scripts.check_workcell_fixed_rays import compare,first_hit

    plane = np.array([[[-1.,-1.,0.],[1.,-1.,0.],[0.,1.,0.]]])
    triangles = np.concatenate([plane-[0,0,1],plane+[0,0,2]])
    view = np.array([0.,0.,1.])
    labels = np.array(["back","front"])
    assert first_hit(triangles,labels,np.zeros(3),view)==dict(node="front",depth_um=2e6)
    assert first_hit(triangles,labels,np.array([0.,0.,3.]),view)["depth_um"]==-1e6
    assert first_hit(triangles,labels,np.array([3.,0.,0.]),view) is None
    data = REFERENCE.parent
    source = compare(data)["workcell.glb"]
    saved = json.loads((data/"workcell-web-400-fixed-rays.json").read_text())
    assert len(source["rows"])==32
    for row,other in zip(source["rows"],saved["decoded.glb"]["rows"],strict=True):
        assert row["hit"]["node"]=="bushing-3-0"
        assert abs(row["hit"]["depth_um"])<1e-6
        np.testing.assert_allclose(row["point_m"],other["point_m"],rtol=0,atol=1e-12)


def test_projected_barrel_margin_and_background_identity():
    import json
    from scripts.check_workcell_contour import compare,margin

    data = REFERENCE.parent
    saved = json.loads((data/"workcell-web-400-contour.json").read_text())
    fresh = compare(data)
    assert fresh["ray_sha256"]==saved["ray_sha256"]
    assert len(fresh["rows"])==8
    assert all(abs(r["margin_um"]-25)<1e-6 for r in fresh["rows"])
    full = json.loads((data/"workcell-web-400-fixed-rays.json").read_text())
    rays = [r for r in full["decoded.glb"]["rows"] if r["inset_um"]==25]
    control = [r for r in saved["rows"] if r["model"]=="workcell"]
    for ray,row in zip(rays,control,strict=True):
        assert (row["margin_um"]<0)==(row["depth_um"] is None)==(ray["hit"]["node"]!="bushing-3-0")
    # A rectangular patch at z=0 spans x from -1 to +1 mm.
    patch = np.array([[[-1,-1,0],[1,-1,0],[1,1,0]],[[-1,-1,0],[1,1,0],[-1,1,0]]])*1e-3
    for side,sign in (("left",-1),("right",1)):
        outside = margin(patch,np.array([sign*.00102,0,0]),0,side)
        assert abs(outside["margin_um"]+20)<1e-6 and outside["depth_um"] is None


def test_equal_triangle_count_does_not_fix_barrel_visibility():
    import json
    from scripts.check_workcell_contour_counts import compare

    data = REFERENCE.parent
    report = compare(data)
    assert report==json.loads((data/"workcell-web-400-contour-counts.json").read_text())
    mixed,isolated = report["rows"]
    assert mixed["hit_histogram"]=={"4":52,"6":68,"8":8}
    assert mixed["web_mask"].count("1")==5 and mixed["matching_phases"]==0
    assert isolated["matching_phases"]==128
    # Independently project the polygon enclosing the cylindrical wall.
    mesh = trimesh.load_scene(data/"isolated-bushing-415-source.glb",process=False).to_mesh()
    ring = mesh.vertices.reshape(128,12,3)[:,6,[0,2]]
    raw = json.loads((data/"workcell-web-400-fixed-rays.json").read_text())
    for phase in (0,2,13):
        polygon = ring[(np.arange(34)*128//34+phase)%128]
        mask = ""
        for ray in raw["workcell.glb"]["rows"]:
            if ray["inset_um"]!=25:
                continue
            t = np.deg2rad(ray["azimuth"])
            right = np.array([np.cos(t),np.sin(t)])
            x = np.array(ray["point_m"])[[0,2]]@right
            projected = polygon@right
            mask += "1" if projected.min()<=x<=projected.max() else "0"
        assert mask==mixed["masks"][phase]


def test_asymmetric_polygon_count_and_triangle_replay():
    import json
    from collections import Counter
    from itertools import product
    from scripts.check_workcell_asymmetric import compare,mask_counts

    bits = [1,2,4,8,4,1,8,2,1]
    expected = Counter()
    for a,b,c in product((-1,0,1),repeat=3):
        expected[bits[a]|bits[b+3]|bits[c+6]] += 1
    states = mask_counts(bits,[0,3,6])
    assert {key:n for key,(n,_) in states.items()}==expected
    data = REFERENCE.parent
    row = compare(data)
    saved = json.loads((data/"workcell-web-400-asymmetric.json").read_text())
    assert row["matching_phases"]==60
    assert row["phase"]==1 and row["changes"]==3 and row["faces"]==814
    assert row["target"]==row["triangle_mask"]=="10011110"
    assert row["steps"]==saved["steps"]
    assert row["matching_polygon_masks"]==saved["matching_polygon_masks"]
    for bit,probe in zip(row["target"],row["probes"],strict=True):
        assert (probe["margin_um"]>0)==(bit=="1")


def test_unseen_barrel_angles():
    import json
    from scripts.check_workcell_holdout import compare

    data = REFERENCE.parent
    saved = json.loads((data/"workcell-web-400-barrel-holdout.json").read_text())
    public = compare(data)
    masks = saved.pop("masks")
    assert public.pop("masks") == {k:masks[k] for k in ("source","control")}
    assert public == saved
    assert set(saved["azimuth_deg"]) == set(range(180,360)) - {180,190,270,280}
    assert masks["source"] == "1"*352
    assert masks["workcell"].count("0") == 75
    assert masks["isolated"].count("0") == 4
    assert sum(a!=b for a,b in zip(masks["workcell"],masks["control"],strict=True)) == 168


def test_barrel_first_hits_exclude_source_occlusions():
    import json
    from collections import Counter
    from scripts.check_workcell_barrel_occlusion import compare, TARGET

    data = REFERENCE.parent
    saved = json.loads((data/"workcell-web-400-barrel-occlusion.json").read_text())
    decoded = saved.pop("decoded.glb")
    assert compare(data) == saved
    plan = json.loads((data/"workcell-web-400-barrel-holdout.json").read_text())
    original = saved["workcell.glb"]["first_hits"]
    visible = [(i,b,x-y,bit) for i,((a,x),(b,y),bit) in enumerate(
        zip(original,decoded["first_hits"],plan["masks"]["workcell"],strict=True)) if a==TARGET]
    assert len(visible)==226
    assert all((node==TARGET)==(bit=="1") for _,node,_,bit in visible)
    lost = [(i,b,d) for i,b,d,_ in visible if b!=TARGET]
    assert len({i//2 for i,_,_ in lost})==50
    assert Counter(b for _,b,_ in lost)=={"bin-3_9abccd":42,"rim-x-3-0":13}
    assert all(46883 < d < 47984 for _,_,d in lost)


def test_barrel_inset_recovery_preserves_visibility_denominator():
    import json
    from scripts.check_workcell_barrel_occlusion import compare, TARGET

    data = REFERENCE.parent
    old = json.loads((data/"workcell-web-400-barrel-occlusion.json").read_text())
    new = json.loads((data/"workcell-web-400-barrel-recovery.json").read_text())
    export = new.pop("decoded.glb")
    assert compare(data,inset_um=100) == new
    assert old["plan_sha256"] == new["plan_sha256"]
    assert old["decoded.glb"]["sha256"] == export["sha256"]
    plan = json.loads((data/"workcell-web-400-barrel-holdout.json").read_text())
    paired = zip(old["workcell.glb"]["first_hits"],old["decoded.glb"]["first_hits"],
                 new["workcell.glb"]["first_hits"],export["first_hits"],strict=True)
    recovered = hidden = 0
    missed = []
    errors = []
    for i,((a,_),(b,_),(c,x),(d,y)) in enumerate(paired):
        if a==TARGET and b!=TARGET:
            hidden += c!=TARGET
            recovered += c==d==TARGET
        if c==TARGET:
            if d==TARGET:
                errors.append(abs(x-y))
            else:
                missed.append((plan["azimuth_deg"][i//2],plan["side_order"][i%2]))
    assert (recovered,hidden)==(46,1)
    assert missed==[(a,"right") for a in range(246,253)]+[(274,"left")]
    assert len(errors)==217 and max(errors)==3961.28
    assert sum(error>100 for error in errors)==191


def test_barrel_pixel_background_majority_and_neighbor_controls():
    import json
    from scripts.check_workcell_barrel_pixel import compare, TARGET

    data = REFERENCE.parent
    saved = json.loads((data/"workcell-web-400-barrel-pixel.json").read_text())
    export = saved.pop("decoded.glb")
    public = compare(data)
    for src, ref, out in zip(public["workcell.glb"]["rows"],saved["workcell.glb"]["rows"],export["rows"],strict=True):
        assert src["angle"] == ref["angle"] == out["angle"]
        for a,b,c in zip(src["samples"],ref["samples"],out["samples"],strict=True):
            area = a["n"]**2
            assert a["counts"]==b["counts"]=={TARGET:area}
            assert abs(a["median_mm"]-b["median_mm"])<1e-5
            assert sum(c["counts"].values())==area
            background = out["angle"] not in (245,253)
            assert (c["counts"]["bin-3_9abccd"]>area/2)==background
            assert (a["median_mm"]-c["median_mm"]>47)==background
            if out["angle"]==250:
                assert c["counts"]=={"bin-3_9abccd":area}


def test_isolated_barrel_pixel_coverage_and_scene_counts():
    import json
    from scripts.check_bushing_pixel_coverage import compare

    data = REFERENCE.parent
    report = compare(data)
    saved = json.loads((data/"bushing-web-415-pixel-coverage.json").read_text())
    scene = json.loads((data/"workcell-web-400-barrel-pixel.json").read_text())
    assert saved["plan_sha256"]==report["plan_sha256"]
    assert len(report["rows"])==10
    for source, paired, full in zip(report["rows"],saved["rows"],scene["decoded.glb"]["rows"],strict=True):
        assert source["angle"]==paired["angle"]==full["angle"]
        assert source["source"]==paired["isolated"]==[n*n for n in (33,65,129)]
        assert paired["workcell"]==[s["counts"].get("bushing-3-0",0) for s in full["samples"]]
        if paired["angle"]==250:
            assert paired["workcell"]==[0,0,0]


def test_common_bushing_depth_pairs_and_missing_coverage():
    import json
    from scripts.check_bushing_pixel_coverage import depth_stats

    depths = dict(source=np.array([1.,2.,3.]),workcell=np.array([1.001,-np.inf,3.]),
                  isolated=np.array([1.,2.,-np.inf]))
    stats = depth_stats(depths)
    assert stats["common"]==1 and stats["workcell"]["median_um"]==1000
    depths["source"][0] = -np.inf
    assert depth_stats(depths)["isolated"] is None
    data = REFERENCE.parent
    saved = json.loads((data/"bushing-web-415-pixel-depth.json").read_text())
    coverage = json.loads((data/"bushing-web-415-pixel-coverage.json").read_text())
    assert saved["sha256"]==coverage["sha256"]
    assert saved["plan_sha256"]==coverage["plan_sha256"]
    for row,ref in zip(saved["rows"],coverage["rows"],strict=True):
        assert [s["common"] for s in row["depth"]]==ref["workcell"]
    finest = [r["depth"][-1] for r in saved["rows"] if r["angle"]!=250]
    assert sum(r["common"] for r in finest)==62229
    assert [sum(r[k]["above_100_um"] for r in finest) for k in ("workcell","isolated")]==[61448,9933]
