import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_heldout_common_sites as study


def test_reproduces_paired_site_screen_and_failures():
    doc = study.study()
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-heldout-common-sites-v1.json"
    assert doc == json.loads(path.read_bytes())
    for policy in doc["policies"].values():
        assert policy["common_samples"] == [0, 1]
        assert len(policy["cases"]) == 9
        assert sum(r["response"] is None for c in policy["cases"] for r in c["sites"]) == 15
        for wall in (2, 3, 4):
            short, middle, long = sorted((c for c in policy["cases"] if c["wall_mm"] == wall),
                                         key=lambda c:c["length_m"])
            for metric in study.METRICS:
                assert short["common_peaks"][metric] < middle["common_peaks"][metric] < long["common_peaks"][metric]
                assert long["common_peaks"][metric] < long["all_accepted_peaks"][metric]
    long = max((c for c in doc["policies"]["teacher"]["cases"] if c["wall_mm"] == 2), key=lambda c:c["length_m"])
    assert long["common_peaks"]["extreme_root_normal_stress_pa"] == pytest.approx(231596.2, abs=.1)


def test_equal_sample_labels_require_matching_cartesian_coordinates():
    sites = [dict(sample=0, goal_m=[0, 0, 0], response=None)]
    with pytest.raises(ValueError, match="goal roster"):
        study.shared_sites([dict(sites=sites), dict(sites=[dict(sites[0], goal_m=[1, 0, 0])])])
    assert study.peaks([]) == dict.fromkeys(study.METRICS)
