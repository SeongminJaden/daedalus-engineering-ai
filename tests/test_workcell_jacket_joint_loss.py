from collections import defaultdict
import json

from scripts.workcell_jacket_joint_loss import ROOT, readings, study


def test_at_most_one_substitution():
    assert readings("ACDA")=={"ACDA","AADA","ABDA","ADDA","ACAA","ACBA","ACCA"}
    assert readings("AABA")=={"AABA"}


def test_independent_exact_pitch_lookup():
    report = study()
    assert report==json.loads((ROOT/"workcell-jacket-joint-loss-v1.json").read_bytes())
    for case in report["cases"]:
        groups = defaultdict(set)
        rows = []
        for start in range(4):
            for step in (1,-1):
                ids = list(range(start,start+5))[::step]
                for lost in ids:
                    visible = [i for i in ids if i!=lost]
                    word = "".join(case["layout"][i] for i in visible)
                    label = tuple(i%2 for i in visible)
                    gaps = tuple(abs(i-j) for i,j in zip(visible,visible[1:]))
                    words = {word}
                    for i,c in enumerate(word):
                        if c in "CD":
                            words.update(word[:i]+r+word[i+1:] for r in "ABCD")
                    for w in words:
                        groups[gaps,w].add(label)
                    rows.append((gaps,words,label))
        resolved = sum(all(groups[g,w]=={label} for w in words) for g,words,label in rows)
        assert resolved==case["ideal_pitch_exact_centers"]["guaranteed_across_substitutions"]
        assert resolved==case["tests"][1]["guaranteed_across_substitutions"]


def test_guaranteed_views_are_subset_of_every_condition():
    adjacent, spaced = study()["cases"]
    for case in (adjacent,spaced):
        for r in case["tests"]:
            for scores in r["conditions"].values():
                assert r["guaranteed_across_substitutions"]<=scores["resolved"]<=r["views"]
                assert scores["resolved_affected"]<=scores["affected"]
    assert spaced["tests"][-1]["conditions"]["clean"]["resolved"]==18
    assert adjacent["tests"][-1]["conditions"]["clean"]["resolved"]==0
