import json

import pytest

from scripts.deep_jaw_route import compare, route, study


def test_disconnected_despite_local_space():
    # A central divider prevents switching lanes between alternating obstructions.
    gates = [(0.,.5,-.0015,-.001),(.5,1.,.001,.0015)]
    clear = route(1.,gates,.2,.0004)
    assert clear["movable"] and not clear["straight"]
    split = route(1.,gates+[(.45,.55,-.002,.002)],.2,.0004)
    assert split["all_open_slabs"] and not split["movable"]


def test_positive_clearance_and_endpoint_guards():
    gates = [(0.,.5,-.001,-.00025),(.5,1.,.00025,.001)]
    assert not route(1.,gates,.2,.0005)["movable"]
    assert route(1.,gates,.2,.000499)["movable"]
    assert not route(1.,gates[:1],.5,.0004)["straight"]
    with pytest.raises(ValueError):
        route(1.,gates,.2,.005)


def test_paired_routes_after_serialization(tmp_path):
    directory = tmp_path/"jaws"
    compare.bundle(directory)
    data = study(directory)
    assert data == json.loads((compare.ROOT/"workcell-deep-jaw-route-v1.json").read_bytes())
    assert len({r["sha256"] for r in data["results"]}) == 4
    for row in data["results"]:
        assert row["local"]["widest"]["width_um"] == pytest.approx(row["width_um"]/2)
        short,long = row["results"]
        assert short["movable"]
        same = row["variant"] == "same_side"
        assert short["straight"] == long["straight"] == long["movable"] == same
