import json

import numpy as np
import pytest

from scripts.workcell_jacket_deletion import ROOT, evaluate, samples, study


def test_archived_deletion_counts_and_visibility():
    report = study()
    assert report==json.loads((ROOT/"workcell-jacket-deletion-v1.json").read_bytes())
    for row in report["scores"]:
        w = row["nominal_width"]
        totals = row["all_views"]
        assert totals["views"]==2*(9-w)*w
        for k,v in totals.items():
            assert row["interior"][k]+row["boundary"][k]==v
        assert totals["order_only"]<=totals["with_pitch"]<=totals["views"]
        assert (totals["with_pitch"]==totals["views"])==(w>=4)
    assert report["scores"][2]["all_views"]["order_only"]==4


def test_same_color_word_can_require_different_visible_labels():
    z = np.arange(8)*9.
    rows = list(samples("ACDAAABA",z,8))
    # Dropping either of two adjacent A strands preserves the visible word.
    a,b = rows[3:5]
    assert a[0]==b[0] and a[1]!=b[1] and a[2]!=b[2]
    assert a[1].count(2)==1 and rows[0][1].count(2)==0
    with pytest.raises(ValueError):
        list(samples("ACDAAABA",z,1))


def test_translation_reflection_and_subthreshold_jitter():
    z = np.arange(8)*9.
    alt = np.array([-2.24,2.24]*4)
    for width in range(2,9):
        baseline = evaluate("ACDAAABA",z,width)
        for shifted in (500-z, z+alt, z-alt):
            assert baseline==evaluate("ACDAAABA",shifted,width)
