import json
from pathlib import Path

import numpy as np
from projects.manipulator import embodiment_tcp_pivot_fixed_sets as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-tcp-pivot-fixed-sets-v1.json"


def test_exact_regeneration_without_selection(monkeypatch):
    def reject(*args):
        raise AssertionError("These pose sets must remain frozen")
    monkeypatch.setattr(study.design,"select",reject)
    report = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(report,indent=2,allow_nan=False)+"\n").encode()
    assert [c["complete_pair_count"] for c in report["cases"].values()] == [1,8,8,1,8]
    assert report["sets"] == {"baseline":[0,1,2],"selected":[1,2,5]}


def test_common_draws_are_by_slot():
    prior = study.design.pivot.pose_solver.route.design.prior
    pool = prior.load(*study.SOURCE)["fit_candidates"]
    held = prior.load(*study.design.readout.SOURCE)["records"][-1]["base_from_flange"]
    noise = study.design.readout.SCENARIOS["translation_noise"]
    errors = []
    for ids in study.SETS.values():
        frames = np.asarray([*(pool[i]["base_from_flange"] for i in ids),held])
        observed = study.design.readout.perturb(frames,3,*noise)
        errors.append(observed[:,:3,3]-frames[:,:3,3])
    np.testing.assert_allclose(errors[0],errors[1],atol=1e-16,rtol=0)
    # Candidate 1 occupies slot 1 in baseline, slot 0 in selected.
    assert not np.allclose(errors[0][1],errors[1][0],atol=1e-8,rtol=0)


def test_holdout_does_not_change_fit_or_offset_scores():
    prior = study.design.pivot.pose_solver.route.design.prior
    archived = prior.load(*study.SOURCE)
    frames = [r["base_from_flange"] for r in archived["fit_candidates"]]
    clean = prior.load(*study.design.readout.SOURCE)
    held = np.array(clean["records"][-1]["base_from_flange"])
    held[0,3] += .001
    settings = study.design.readout.SCENARIOS["rotation_noise"]
    result = study.compare_scenario(frames,held,(clean["synthetic_tip_offset_m"],clean["synthetic_pivot_base_m"]),settings,[0])
    old = json.loads(ARCHIVE.read_bytes())["cases"]["rotation_noise"]["trials"][0]
    for arm in study.SETS:
        updated = result["trials"][0][arm]
        assert updated["fit_observations_sha256"] == old[arm]["fit_observations_sha256"]
        assert updated["fit"] == old[arm]["fit"]
        assert updated["scores"]["tcp_offset_error_m"] == old[arm]["scores"]["tcp_offset_error_m"]
        for field in ("verification_clean_m","verification_observed_m"):
            assert updated["scores"][field] > old[arm]["scores"][field]+.0005
