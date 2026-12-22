import json
from pathlib import Path

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_detour_rib_trace as model


def test_batch_extrema_against_independent_scalar_cut_replay():
    f = np.array([[1.,-2.,3.],[4.,5.,-6.]])
    m = np.array([[.7,0.,0.],[1.,0.,.92]])
    span,w = 46.8,12.5
    stages = {"move":dict(first_substep=0,end_substep_exclusive=2)}
    batch = model.responses(f,m,span,w,stages)
    for key in model.load.LIMITS_PA:
        peaks = [max(model.load.section(force,moment,c,n,d,w)[key]
                     for _,c,n,d in model.load.cuts(span)) for force,moment in zip(f,m)]
        assert batch["peaks"][key]["value"] == pytest.approx(max(peaks))
        assert batch["peaks"][key]["substep"] == np.argmax(peaks)
        assert batch["failed_substeps"][key] == sum(x>model.load.LIMITS_PA[key] for x in peaks)


def test_full_archive_identity_and_peak_witnesses():
    path = Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-behavior-clone-detour-rib-trace-v1.json"
    data = json.loads(path.read_text())
    frozen = model.prior.fb.dynamics.load(*model.grid.SOURCE)
    assert len(data["cases"]) == 4
    for case in data["cases"]:
        src = frozen["cases"][f'{case["original_wall_mm"]}mm'][str(case["payload_g"])]
        assert case["trace_sha256"] == src["trace_sha256"]
        assert case["sample_count"] == src["sample_count"]
        assert len(case["evaluated"]) == 18
        for row in case["evaluated"]:
            for key,witness in row["peaks"].items():
                stage = case["stages"][witness["stage"]]
                assert stage["first_substep"] <= witness["substep"] < stage["end_substep_exclusive"]
                assert (witness["value"]>data["limits_pa"][key]) == (row["failed_substeps"][key]>0)
            expected = {("2mm_275", 12.): 536, ("3mm_275", 12.): 736}.get((case["case"], row["width_mm"]), 0)
            assert row["failed_substeps"] == {"normal_pa": expected, "transverse_shear_pa": 0}
            assert row["passes"] == (expected == 0)
