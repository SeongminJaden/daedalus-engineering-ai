import json

from scripts.workcell_jacket_direction import ROOT, readings, study


def test_cues_preserve_or_increase_coverage():
    report = study()
    assert report==json.loads((ROOT/"workcell-jacket-direction-v1.json").read_bytes())
    for c in report["cases"]:
        modes = c["modes"]
        for mode in modes.values():
            assert mode["forward"]==mode["reverse"]
            assert mode["guaranteed"]==2*mode["forward"]<=mode["clean_resolved"]<=40
        for cue in ("start","direction"):
            assert modes["unknown"]["guaranteed"]<=modes[cue]["guaranteed"]<=modes["both"]["guaranteed"]
        if c["radius_mm"]==2.26:
            assert modes["direction"]["guaranteed"]==0
        if c["radius_mm"]==2.24 and c["indices"]==[2,4]:
            assert modes["direction"]["guaranteed"]==40


def test_witnesses_have_incompatible_labels_and_overlapping_observations():
    for case in study()["cases"]:
        for key,m in case["modes"].items():
            w=m["ambiguity"]
            if not w:
                assert m["guaranteed"]==40
                continue
            a,b=w["first"],w["second"]
            assert [i%2 for i in a]!=[i%2 for i in b]
            assert w["shared_reading"] in readings(w["first_code"])&readings(w["second_code"])
            assert w["overlap_mm"]<=case["radius_mm"]
            if key in ("direction","both"):
                assert (a[1]-a[0])*(b[1]-b[0])>0
            if key in ("start","both"):
                assert max(a+b)-min(a+b)<=4
