import json
from itertools import combinations
import math
import pytest
from projects.manipulator import embodiment_behavior_clone_pose_pairs as m


def archive():
    d=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-pose-pairs-v1.json").read_text())
    m.fb.bc.verify(d)
    return d


def test_frontier_and_complete_ranking():
    d=archive()
    assert d==json.loads(json.dumps(m.study()))
    rows=d["ranked_pairs"]
    assert sorted(tuple(r["ticks"]) for r in rows)==list(combinations(range(0,97,12),2))
    assert d["pareto_pairs"]==[[0,60],[0,72],[0,84],[0,96]]
    assert sum(r["distinguishes_at_registered_bound"] for r in rows)==33
    assert all(r["static_headroom_nm"]>=0 for r in rows)
    assert rows[0]["worst_ambiguity_nm"]>d["prior_hold_threshold_nm"]


def test_tick_rounded_segments_obey_original_rate_and_acceleration():
    d=archive()
    for r in d["ranked_pairs"]:
        stops=sorted(set((0,*r["ticks"],96)))
        for a,b,ticks in zip(stops[:-1],stops[1:],r["stop_cost"]["segment_ticks"],strict=True):
            distance=m.fraction(b)-m.fraction(a)
            assert distance/(ticks/96)<=1+1e-14
            assert distance/(ticks/96)**2<=1+1e-14
            assert ticks-1 < 96*math.sqrt(distance)
    assert m.stop_cost([0,96])["incremental_s"]==pytest.approx(.1)
