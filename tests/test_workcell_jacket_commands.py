from itertools import combinations
import json

from scripts import workcell_jacket_commands as s


def test_touching_windows_and_impossible_bin():
    assert s.cover([(0,1),(1,2)])["commands"][0]["shift_mm"]==1
    assert s.cover([(1,0)])==dict(infeasible=[0],commands=None)


def test_commands_cover_footprints_and_witnesses_force_lower_bound():
    data=json.loads((s.DATA/"workcell-jacket-commands-v1.json").read_bytes())
    for key in ("source","export"):
        r=data[key]
        fine=r["fine_intervals_mm"]
        assert len(fine)==s.N
        for case in r["cases"]:
            n=case["bin_count"]
            step=s.N//n
            spans=[(max(x for x,y in fine[i:i+step]),min(y for x,y in fine[i:i+step]))
                   for i in range(0,s.N,step)]
            assert case["infeasible"]==[i for i,(x,y) in enumerate(spans) if x>y]
            if case["infeasible"]:
                assert case["commands"] is None
                continue
            commands=case["commands"]
            assert sorted(i for c in commands for i in c["bins"])==list(range(n))
            for c in commands:
                assert all(spans[i][0]<=c["shift_mm"]<=spans[i][1] for i in c["bins"])
            for a,b in combinations(commands,2):
                assert spans[a["witness"]][1]<spans[b["witness"]][0]
    assert [len(c["commands"] or []) for c in data["export"]["cases"]]==[0]*6+[9,8]
