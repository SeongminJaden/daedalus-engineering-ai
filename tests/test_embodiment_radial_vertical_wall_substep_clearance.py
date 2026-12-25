import json

import numpy as np
import pytest

from projects.manipulator import embodiment_radial_vertical_wall_substep_clearance as study


def arm():
    paths = study.parent.prefix.paths
    return paths.transfer.wall.section_arm(paths.radial.bc._changed_forearm_length(paths.radial.bc.build_arm(),-.02),(40,80,4))


def test_reproduction_and_complete_coverage():
    report = study.audit()
    text = json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)
    assert study.ARCHIVE.read_bytes() == (text+"\n").encode()
    matrix = np.array(report["lower_mm_by_substep_pair"])
    assert matrix.shape == (2240,10)
    assert report["verified_endpoint_count"] == 280
    assert report["plant_node_count"] == 2241
    assert report["certified_count"] == np.sum(matrix > report["certification_threshold_mm"])
    assert report["unresolved_count"] + report["certified_count"] == matrix.size


def test_reject_altered_terminal_velocity():
    trace = json.loads(study.parent.HOLD_PATH.read_bytes())["trace"][:2]
    trace[-1]["qd_rad_s"][0] += 1e-12
    with pytest.raises(ValueError,match="endpoint"):
        study.reconstruct(arm(),[trace])


def test_weakest_substep_and_exact_stock():
    report = json.loads(study.ARCHIVE.read_bytes())
    weak = report["weakest"]
    start = json.loads(study.parent.HOLD_PATH.read_bytes())["trace"]
    fourth_start = report["site_start_ticks"][3]
    tick = weak["controller_tick"] - fourth_start
    assert 0 <= tick < len(start)-1
    robot = arm()
    nodes, _ = study.reconstruct(robot,[start[tick:tick+2]])
    i = weak["substep"] % 8
    assert [weak["q0_rad"],weak["q1_rad"]] == [nodes[i][0],nodes[i+1][0]]
    measure = study.physics.schedule.stock_evaluator(robot)
    for q in np.linspace(weak["q0_rad"],weak["q1_rad"],5):
        pairs = measure(dict(tick=0,q_rad=q.tolist()))["pairs"]
        actual, = [row for row in pairs if row["pair"]==weak["pair"]]
        assert actual["status"] == "positive_gap" and actual["distance_mm"] + 1e-6 >= weak["lower_mm"]
