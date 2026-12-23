import json
from pathlib import Path
import numpy as np
import pytest
pytest.importorskip("build123d")
from projects.manipulator import embodiment_independent_motion_stock as m


def test_regenerated_archive_and_sample_grid():
    r=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-motion-stock-v1.json"
    assert r==json.loads(path.read_text())
    for c in r["cases"]:
        samples=c["samples"]
        assert len(samples)==13 and len({s["q_sha256"] for s in samples})==13
        assert sum(s["endpoint"] is not None for s in samples)==4
        for i in range(3):
            segment=samples[i*4:i*4+5]
            a,b=[np.array(s["q_rad"]) for s in (segment[0],segment[-1])]
            for j,s in enumerate(segment):
                np.testing.assert_allclose(s["q_rad"],a+(b-a)*j/4,atol=1e-14,rtol=0)
                assert len({tuple(p["pair"]) for p in s["pairs"]})==10
                assert all(p["passes"]==(p["distance_mm"]>=1 and p["common_volume_mm3"]==0 and
                                         p["status"]=="positive_gap") for p in s["pairs"])
