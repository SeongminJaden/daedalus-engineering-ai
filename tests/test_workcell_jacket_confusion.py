import json

from scripts.workcell_jacket_confusion import ROOT, classify, study


def test_frozen_and_expanded_width_five():
    report = study()
    assert report==json.loads((ROOT/"workcell-jacket-confusion-v1.json").read_bytes())
    old = report["frozen"][4]["conditions"]
    assert old["CD"]["unseen"]==4 and old["DC"]["unseen"]==6
    assert report["frozen"][3]["conditions"]["DC"]["wrong"]==2
    for r in report["expanded"]:
        assert (r["worst_correct"]==r["views"]) == (r["width"]>=5)
        for counts in r["conditions"].values():
            assert sum(counts.values())==r["views"]
            assert counts["wrong"]==counts["unseen"]==0


def test_opposite_label_intersections_without_classifier():
    archive = json.loads((ROOT/"workcell-jacket-pair-v1.json").read_bytes())
    report = study()
    for case,result in zip(archive["cases"],report["placements"],strict=True):
        layout = case["layout"]
        assert case["indices"]==result["indices"]
        for width in range(1,9):
            groups = [set(),set()]
            for i in range(9-width):
                for step in (1,-1):
                    word = layout[i:i+width][::step]
                    parity = (i if step==1 else i+width-1)%2
                    for j,code in enumerate(word):
                        for replacement in ("ABCD?" if code in "CD" else code+"?"):
                            groups[parity].add(word[:j]+replacement+word[j+1:])
            assert groups[0].isdisjoint(groups[1]) == (width>=(result["minimum_width"] or 9))


def test_mirrored_landmarks_can_collapse_even_in_full_view():
    row = classify("CBAAAABD",8,extended=True)
    assert row["conditions"]["clean"]["correct"]==2
    assert row["conditions"]["CD"]["ambiguous"]==2
