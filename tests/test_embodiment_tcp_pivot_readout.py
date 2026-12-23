import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation
from projects.manipulator import embodiment_tcp_pivot_readout as study

ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-tcp-pivot-readout-v1.json"


def test_reproducible_archive_and_outputs():
    report = study.study()
    assert ARCHIVE.read_bytes() == (json.dumps(report,indent=2,allow_nan=False)+"\n").encode()
    digest = study.pivot.pose_solver.route.design.prior.clone.bc._digest
    for case in report["cases"]:
        for trial in case["trials"]:
            assert trial["output_sha256"] == digest({k:trial[k] for k in ("fit","scores")})
            assert trial["fit"]["rank"] == 6
    assert [len(c["trials"]) for c in report["cases"]] == [1,8,8,1,8]


def test_holdout_cannot_change_estimate():
    source = study.pivot.pose_solver.route.design.prior.load(*study.SOURCE)
    frames = np.asarray([r["base_from_flange"] for r in source["records"]])
    true_tip, true_pivot = source["synthetic_tip_offset_m"],source["synthetic_pivot_base_m"]
    before = study.evaluate(frames[:3],frames[3],frames[3],true_tip,true_pivot)
    changed = frames[3].copy()
    changed[0,3] += .001
    after = study.evaluate(frames[:3],changed,frames[3],true_tip,true_pivot)
    assert before["fit"] == after["fit"] == source["fit"]
    assert before["fit_observations_sha256"] == after["fit_observations_sha256"]
    assert before["verification_pose_sha256"] != after["verification_pose_sha256"]
    assert after["scores"]["verification_clean_m"] < 1e-12
    np.testing.assert_allclose(after["scores"]["verification_observed_m"],.001,atol=1e-14)


def test_rotation_frame_and_quantizer():
    f = np.repeat(np.eye(4)[None],4,axis=0)
    f[:,:3,:3] = Rotation.from_euler("z",90,degrees=True).as_matrix()
    f[:,:3,3] = [.000142,-.000049,.000268]
    t,a,grid = study.SCENARIOS["combined"]
    noisy = study.perturb(f,3,t,a,0.)
    combined = study.perturb(f,3,t,a,grid)
    np.testing.assert_array_equal(combined[:,:3,3],np.rint(noisy[:,:3,3]/grid)*grid)
    rng = np.random.Generator(np.random.PCG64(3))
    rng.uniform(-1,1,(4,3))
    local = rng.uniform(-1,1,(4,3))*a
    actual = Rotation.from_matrix(np.swapaxes(f[:,:3,:3],1,2) @ combined[:,:3,:3]).as_rotvec()
    np.testing.assert_allclose(actual,local,atol=1e-14)
